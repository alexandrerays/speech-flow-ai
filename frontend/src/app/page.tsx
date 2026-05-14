'use client';

import { useState } from 'react';
import { UploadCloud, Link2, Globe, User, Lock, Infinity, Clock, Target } from 'lucide-react';

interface TranscriptionStatus {
  id: string;
  status: 'idle' | 'processing' | 'completed' | 'error';
  text?: string;
  error?: string;
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState('');
  const [language, setLanguage] = useState('auto');
  const [transcription, setTranscription] = useState<TranscriptionStatus>({
    id: '',
    status: 'idle'
  });
  const [isLoading, setIsLoading] = useState(false);
  const [summary, setSummary] = useState<string[]>([]);
  const [isGeneratingSummary, setIsGeneratingSummary] = useState(false);

  const generateSummary = async (text: string, lang?: string) => {
    setIsGeneratingSummary(true);
    try {
      const response = await fetch('http://localhost:8001/api/summarize', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text, language: lang }),
      });

      if (!response.ok) {
        throw new Error('Failed to generate summary');
      }

      const data = await response.json();
      setSummary(data.summary);
    } catch (error) {
      console.error('Error generating summary:', error);
      // Fallback to simple summary if API call fails
      const sentences = text
        .split(/[.!?]+/)
        .map(s => s.trim())
        .filter(s => s.length > 20)
        .slice(0, 3);
      setSummary(sentences);
    } finally {
      setIsGeneratingSummary(false);
    }
  };

  const handleFileUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setIsLoading(true);
    setTranscription({ id: '', status: 'processing' });
    setSummary([]);

    try {
      const formData = new FormData();
      formData.append('file', file);
      if (language && language !== 'auto') {
        formData.append('language', language);
      }

      const response = await fetch('http://localhost:8001/api/transcribe-file', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to transcribe file');
      }

      setTranscription({
        id: '',
        status: 'completed',
        text: data.text,
      });
      if (data.text) {
        await generateSummary(data.text, language === 'auto' ? undefined : language);
      }
      setIsLoading(false);
    } catch (error) {
      setTranscription({
        id: '',
        status: 'error',
        error: error instanceof Error ? error.message : 'Failed to transcribe file',
      });
      setIsLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setTranscription({ id: '', status: 'processing' });
    setSummary([]);

    try {
      const response = await fetch('http://localhost:8001/api/transcribe', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          youtube_url: url,
          language: language === 'auto' ? null : language
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to transcribe video');
      }

      setTranscription({
        id: '',
        status: 'completed',
        text: data.text,
      });
      if (data.text) {
        await generateSummary(data.text, language === 'auto' ? undefined : language);
      }
      setIsLoading(false);
    } catch (error) {
      setTranscription({
        id: '',
        status: 'error',
        error: error instanceof Error ? error.message : 'Failed to start transcription',
      });
      setIsLoading(false);
    }
  };

  const handleClearTranscription = () => {
    setTranscription({ id: '', status: 'idle' });
    setSummary([]);
  };

  const handleSaveTranscription = () => {
    if (transcription.text) {
      const blob = new Blob([transcription.text], { type: 'text/plain' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'transcription.txt';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    }
  };

  const handleCopyToClipboard = async () => {
    if (transcription.text) {
      await navigator.clipboard.writeText(transcription.text);
    }
  };

  return (
    <div className="min-h-screen bg-[#111827] flex flex-col items-center justify-center">
      {/* Header */}
      <header className="w-full flex flex-col items-center mt-12 mb-8 px-4">
        <h1 className="text-4xl md:text-5xl font-extrabold text-white text-center mb-4 leading-tight max-w-2xl">
          SpeechFlowAI - Your Ultimate AI Transcription Service
        </h1>
        <p className="text-lg md:text-xl text-gray-300 text-center max-w-xl">
          Get your audio and video files transcribed by an AI transcription service.
        </p>
      </header>

      {/* Main Cards */}
      <main className="w-full flex flex-col items-center">
        <div className="w-full max-w-4xl flex flex-col md:flex-row gap-8 justify-center items-stretch">
          {/* Local File Upload Card */}
          <form
            className="flex-1 bg-gray-800 rounded-2xl shadow-lg p-8 flex flex-col items-center border border-gray-700 min-w-[300px] max-w-md mx-auto"
            onSubmit={handleFileUpload}
          >
            <div className="bg-green-900/50 rounded-full p-4 mb-4 shadow-sm">
              <UploadCloud className="text-green-400 w-8 h-8" />
            </div>
            <h2 className="text-xl font-semibold mb-2 text-white text-center">Transcribe a local file</h2>
            <p className="text-gray-400 mb-4 text-center">Upload a video or audio file from your local device to transcribe</p>

            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="w-full border border-gray-600 rounded-lg px-4 py-2 mb-3 focus:outline-none focus:border-blue-500 transition text-sm bg-gray-700 text-white"
            >
              <option value="auto">Auto-detect language</option>
              <option value="pt">Portuguese (Português)</option>
              <option value="en">English</option>
              <option value="es">Spanish (Español)</option>
              <option value="fr">French (Français)</option>
              <option value="de">German (Deutsch)</option>
              <option value="it">Italian (Italiano)</option>
              <option value="ja">Japanese (日本語)</option>
              <option value="ko">Korean (한국어)</option>
              <option value="zh">Chinese (中文)</option>
              <option value="ru">Russian (Русский)</option>
            </select>

            <label className="w-full cursor-pointer border-2 border-dashed border-gray-600 rounded-lg p-3 flex flex-col items-center justify-center text-gray-400 hover:border-blue-500 transition mb-4">
              <input
                type="file"
                accept="audio/*,video/*"
                className="hidden"
                onChange={e => setFile(e.target.files?.[0] || null)}
              />
              <span className="flex items-center gap-2 text-base">
                <UploadCloud className="w-5 h-5" />
                Click to upload or drag and drop
              </span>
              {file && <span className="mt-1 text-blue-400 font-medium text-sm">{file.name}</span>}
            </label>
            <button
              type="submit"
              disabled={!file || isLoading}
              className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-lg transition text-base shadow-md"
            >
              Try FREE transcription
            </button>
          </form>

          {/* Online URL Card */}
          <form 
            className="flex-1 bg-gray-800 rounded-2xl shadow-lg p-8 flex flex-col items-center border border-gray-700 min-w-[300px] max-w-md mx-auto"
            onSubmit={handleSubmit}
          >
            <div className="bg-blue-900/50 rounded-full p-4 mb-4 shadow-sm">
              <Link2 className="text-blue-400 w-8 h-8" />
            </div>
            <h2 className="text-xl font-semibold mb-2 text-white text-center">Transcribe an online file</h2>
            <p className="text-gray-400 mb-4 text-center">Paste a URL of an online media file from the following site to transcribe</p>

            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="w-full border border-gray-600 rounded-lg px-4 py-2 mb-3 focus:outline-none focus:border-blue-500 transition text-sm bg-gray-700 text-white"
            >
              <option value="auto">Auto-detect language</option>
              <option value="pt">Portuguese (Português)</option>
              <option value="en">English</option>
              <option value="es">Spanish (Español)</option>
              <option value="fr">French (Français)</option>
              <option value="de">German (Deutsch)</option>
              <option value="it">Italian (Italiano)</option>
              <option value="ja">Japanese (日本語)</option>
              <option value="ko">Korean (한국어)</option>
              <option value="zh">Chinese (中文)</option>
              <option value="ru">Russian (Русский)</option>
            </select>

            <input
              type="url"
              placeholder="youtube.com"
              className="w-full border border-gray-600 rounded-lg px-4 py-3 mb-4 focus:outline-none focus:border-blue-500 transition text-base bg-gray-700 text-white placeholder-gray-400"
              value={url}
              onChange={e => setUrl(e.target.value)}
              required
            />
            <button
              type="submit"
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-lg transition text-base shadow-md"
            >
              Try FREE transcription
            </button>
          </form>
        </div>

        {/* Transcription Result */}
        {(transcription.status === 'processing' || transcription.status === 'completed' || transcription.status === 'error') && (
          <div className="w-full max-w-4xl mt-8 bg-gray-800 rounded-2xl shadow-lg p-8 border border-gray-700">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-white">Transcription Result</h2>
              <div className="flex gap-2">
                {transcription.status === 'completed' && transcription.text && (
                  <>
                    <button
                      onClick={handleSaveTranscription}
                      className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg transition text-sm shadow-sm flex items-center gap-2"
                    >
                      <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
                        <path fillRule="evenodd" d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm3.293-7.707a1 1 0 011.414 0L9 10.586V3a1 1 0 112 0v7.586l1.293-1.293a1 1 0 111.414 1.414l-3 3a1 1 0 01-1.414 0l-3-3a1 1 0 010-1.414z" clipRule="evenodd" />
                      </svg>
                      Save as Text
                    </button>
                    <button
                      onClick={handleCopyToClipboard}
                      className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg transition text-sm shadow-sm flex items-center gap-2"
                    >
                      <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16h8M8 12h8m-8-4h8M4 6h16M4 6v12a2 2 0 002 2h12a2 2 0 002-2V6" />
                      </svg>
                      Copy to Clipboard
                    </button>
                  </>
                )}
                <button
                  onClick={handleClearTranscription}
                  className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-gray-200 font-medium rounded-lg transition text-sm shadow-sm flex items-center gap-2"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                  Clear
                </button>
              </div>
            </div>

            {transcription.status === 'processing' && (
              <div className="flex items-center justify-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
                <span className="ml-3 text-gray-300">Transcribing your audio...</span>
              </div>
            )}

            {transcription.status === 'error' && (
              <div className="bg-red-900/50 border border-red-800 rounded-lg p-4 text-red-300">
                {transcription.error || 'An error occurred during transcription'}
              </div>
            )}

            {transcription.status === 'completed' && transcription.text && (
              <>
                <div className="bg-gray-700 rounded-lg p-6 mb-4">
                  <pre className="whitespace-pre-wrap text-gray-200 font-mono text-sm">
                    {transcription.text}
                  </pre>
                </div>
                <div className="bg-gray-700/50 rounded-lg p-6 border border-gray-600">
                  <div className="flex justify-between items-center mb-3">
                    <h3 className="text-lg font-semibold text-white">Summary</h3>
                    {isGeneratingSummary && (
                      <div className="flex items-center gap-2 text-blue-400 text-sm">
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-400"></div>
                        <span>Generating summary...</span>
                      </div>
                    )}
                  </div>
                  {summary.length > 0 ? (
                    <ul className="space-y-2">
                      {summary.map((point, index) => (
                        <li key={index} className="flex items-start gap-2 text-gray-200">
                          <span className="text-blue-400 mt-1">•</span>
                          <span>{point}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-gray-400 italic">No summary available</p>
                  )}
                </div>
              </>
            )}
          </div>
        )}
      </main>

      {/* Feature Bar */}
      <footer className="w-full max-w-4xl mt-12 mb-8 px-4 flex flex-wrap justify-center gap-6">
        <div className="flex items-center gap-2 text-gray-300 text-base">
          <Target className="w-5 h-5 text-pink-400" />
          <span>Highest accuracy</span>
        </div>
        <div className="flex items-center gap-2 text-gray-300 text-base">
          <Infinity className="w-5 h-5 text-blue-400" />
          <span>Unlimited use</span>
        </div>
        <div className="flex items-center gap-2 text-gray-300 text-base">
          <Globe className="w-5 h-5 text-green-400" />
          <span>10 languages supported</span>
        </div>
        <div className="flex items-center gap-2 text-gray-300 text-base">
          <Lock className="w-5 h-5 text-yellow-400" />
          <span>Private and secure</span>
        </div>
      </footer>
    </div>
  );
}
