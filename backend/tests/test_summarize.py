import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app import main


class FakeCompletions:
    def __init__(self, content=None, error=None):
        self.content = content
        self.error = error

    async def create(self, **kwargs):
        if self.error:
            raise self.error
        message = SimpleNamespace(content=self.content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def fake_client(**kwargs):
    return SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions(**kwargs)))


def summarize(text="Some transcribed text.", language=None):
    request = main.SummaryRequest(text=text, language=language)
    return asyncio.run(main.generate_summary(request))


def test_missing_api_key_returns_clean_error(monkeypatch):
    monkeypatch.setattr(main, "client", None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(HTTPException) as exc_info:
        summarize()

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "OpenAI API key not configured"


def test_upstream_error_does_not_leak_details(monkeypatch):
    error = RuntimeError("Incorrect API key provided: sk-test-1234")
    monkeypatch.setattr(main, "client", fake_client(error=error))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-1234")

    with pytest.raises(HTTPException) as exc_info:
        summarize()

    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Failed to generate summary"
    assert "Traceback" not in exc_info.value.detail
    assert "sk-test" not in exc_info.value.detail


def test_summary_returns_three_bullet_points(monkeypatch):
    content = "- First point\n• Second point\n* Third point\n- Extra point"
    monkeypatch.setattr(main, "client", fake_client(content=content))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-1234")

    assert summarize() == {"summary": ["First point", "Second point", "Third point"]}
