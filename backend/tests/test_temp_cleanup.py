import asyncio
import os
import time

import pytest

from app import main


@pytest.fixture
def temp_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "TEMP_DIR", str(tmp_path))
    return tmp_path


def make_file(directory, name, age_seconds=0):
    path = directory / name
    path.write_bytes(b"audio")
    mtime = time.time() - age_seconds
    os.utime(path, (mtime, mtime))
    return path


def test_cleanup_removes_only_stale_files(temp_dir):
    stale = make_file(temp_dir, "stale.mp3", age_seconds=main.STALE_TEMP_FILE_SECONDS + 60)
    fresh = make_file(temp_dir, "in-progress.mp3", age_seconds=5)

    main.cleanup_stale_temp_files()

    assert not stale.exists()
    assert fresh.exists()


class FakeYoutubeDL:
    def __init__(self, opts):
        self.outtmpl = opts["outtmpl"]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=False):
        return {"title": "Test video", "formats": []}

    def download(self, urls):
        with open(self.outtmpl, "wb") as f:
            f.write(b"fake mp3 data")


class FakeModel:
    def transcribe(self, path, **kwargs):
        return {"text": "hello world", "language": "en"}


def test_transcribe_keeps_other_requests_files(temp_dir, monkeypatch):
    monkeypatch.setattr(main.yt_dlp, "YoutubeDL", FakeYoutubeDL)
    monkeypatch.setattr(main.whisper, "load_model", lambda name: FakeModel())
    other_request_file = make_file(temp_dir, "other-request.mp3", age_seconds=5)

    request = main.TranscriptionRequest(youtube_url="https://www.youtube.com/watch?v=abc")
    response = asyncio.run(main.transcribe_video(request))

    assert response.status == "completed"
    assert response.text == "hello world"
    assert other_request_file.exists()
    # The request's own audio file is still cleaned up afterwards.
    assert [p.name for p in temp_dir.iterdir()] == ["other-request.mp3"]
