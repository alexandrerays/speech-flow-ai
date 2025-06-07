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
  const [transcription, setTranscription] = useState<TranscriptionStatus>({
    id: '',
    status: 'idle'
  });
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setTranscription({ id: '', status: 'processing' });
  
    try {
      const response = await fetch('http://localhost:8000/api/transcribe', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ youtube_url: url }),
      });
  
      const data = await response.json();
      setTranscription({
        id: '',
        status: 'completed',
        text: data.text,
      });
      setIsLoading(false);
    } catch (error) {
      setTranscription({
        id: '',
        status: 'error',
        error: 'Failed to start transcription',
      });
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f7f9fb] flex flex-col items-center justify-center">
      {/* Header */}
      <header className="w-full flex flex-col items-center mt-12 mb-8 px-4">
        <h1 className="text-4xl md:text-5xl font-extrabold text-gray-900 text-center mb-4 leading-tight max-w-2xl">
          AI transcription
        </h1>
        <p className="text-lg md:text-xl text-gray-600 text-center max-w-xl">
          Get your audio and video files transcribed by an AI transcription service.
        </p>
      </header>

      {/* Main Cards */}
      <main className="w-full flex flex-col items-center">
        <div className="w-full max-w-4xl flex flex-col md:flex-row gap-8 justify-center items-stretch">
          {/* Local File Upload Card */}
          <div className="flex-1 bg-white rounded-2xl shadow-lg p-8 flex flex-col items-center border border-gray-100 min-w-[300px] max-w-md mx-auto">
            <div className="bg-green-100 rounded-full p-4 mb-4 shadow-sm">
              <UploadCloud className="text-green-600 w-8 h-8" />
            </div>
            <h2 className="text-xl font-semibold mb-2 text-gray-900 text-center">Transcribe a local file</h2>
            <p className="text-gray-500 mb-5 text-center">Upload a video or audio file from your local device to transcribe</p>
            <label className="w-full cursor-pointer border-2 border-dashed border-gray-200 rounded-lg p-6 flex flex-col items-center justify-center text-gray-400 hover:border-blue-400 transition mb-4 min-h-[90px]">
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
              {file && <span className="mt-2 text-blue-600 font-medium">{file.name}</span>}
            </label>
            <button className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-lg transition mb-2 text-base shadow-md">
              Try FREE transcription
            </button>
          </div>

          {/* Online URL Card */}
          <form
            className="flex-1 bg-white rounded-2xl shadow-lg p-8 flex flex-col items-center border border-gray-100 min-w-[300px] max-w-md mx-auto"
            onSubmit={handleSubmit}
          >
            <div className="bg-blue-100 rounded-full p-4 mb-4 shadow-sm">
              <Link2 className="text-blue-600 w-8 h-8" />
            </div>
            <h2 className="text-xl font-semibold mb-2 text-gray-900 text-center">Transcribe an online file</h2>
            <p className="text-gray-500 mb-5 text-center">Paste a URL of an online media file from the following site to transcribe</p>
            <input
              type="url"
              placeholder="youtube.com | facebook.com | tiktok.com..."
              className="w-full border border-gray-200 rounded-lg px-4 py-3 mb-4 focus:outline-none focus:border-blue-500 transition text-base bg-gray-50"
              value={url}
              onChange={e => setUrl(e.target.value)}
              required
            />
            <button
              type="submit"
              className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 rounded-lg transition mb-2 text-base shadow-md"
            >
              Try FREE transcription
            </button>
          </form>
        </div>

        {/* Transcription Result */}
        {(transcription.status === 'processing' || transcription.status === 'completed' || transcription.status === 'error') && (
          <div className="w-full max-w-4xl mt-8 bg-white rounded-2xl shadow-lg p-8 border border-gray-100">
            <h2 className="text-xl font-semibold mb-4 text-gray-900">Transcription Result</h2>
            
            {transcription.status === 'processing' && (
              <div className="flex items-center justify-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                <span className="ml-3 text-gray-600">Transcribing your audio...</span>
              </div>
            )}

            {transcription.status === 'error' && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-red-600">
                {transcription.error || 'An error occurred during transcription'}
              </div>
            )}

            {transcription.status === 'completed' && transcription.text && (
              <div className="bg-gray-50 rounded-lg p-6">
                <pre className="whitespace-pre-wrap text-gray-800 font-mono text-sm">
                  {transcription.text}
                </pre>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Feature Bar */}
      <footer className="w-full max-w-5xl mx-auto mt-14 mb-10 flex flex-wrap justify-center gap-8 px-4">
        <div className="flex items-center gap-2 text-gray-700 text-base">
          <Target className="w-5 h-5 text-pink-500" />
          <span>Highest accuracy</span>
        </div>
        <div className="flex items-center gap-2 text-gray-700 text-base">
          <Infinity className="w-5 h-5 text-blue-500" />
          <span>Unlimited use</span>
        </div>
        <div className="flex items-center gap-2 text-gray-700 text-base">
          <Globe className="w-5 h-5 text-green-500" />
          <span>99+ languages supported</span>
        </div>
        <div className="flex items-center gap-2 text-gray-700 text-base">
          <User className="w-5 h-5 text-blue-700" />
          <span>Speaker identification</span>
        </div>
        <div className="flex items-center gap-2 text-gray-700 text-base">
          <Clock className="w-5 h-5 text-purple-500" />
          <span>6-hour files</span>
        </div>
        <div className="flex items-center gap-2 text-gray-700 text-base">
          <Lock className="w-5 h-5 text-yellow-500" />
          <span>Private and secure</span>
        </div>
      </footer>
    </div>
  );
} 