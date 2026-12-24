# SpeechFlowAI - Your Ultimate AI Transcription Service

A modern web application that transcribes audio from YouTube videos and local files into text using AI. Built with TypeScript (Next.js) for the frontend and Python (FastAPI) for the backend.

<div>
    <a href="https://www.loom.com/share/4ae900a61f2b4889bef7e8c0cbf72b53">
    </a>
    <a href="https://www.loom.com/share/4ae900a61f2b4889bef7e8c0cbf72b53">
      <img style="max-width:300px;" src="https://cdn.loom.com/sessions/thumbnails/4ae900a61f2b4889bef7e8c0cbf72b53-3b14880e35aaa93a-full-play.gif#t=0.1">
    </a>
  </div>

  
## Features

- 🎯 YouTube video transcription
- 📁 Local audio/video file upload
- 🤖 AI-powered summary generation (3 key bullet points)
- 📋 Copy to clipboard functionality
- 💾 Save transcriptions as text files
- 🌍 Multi-language support (10+ languages with auto-detection)
- 🎨 Modern dark theme UI
- 🔄 Real-time transcription status updates
- 🎵 Supports multiple audio/video formats
- 🔒 Secure and private processing

## Tech Stack

### Frontend
- Next.js 14 (React)
- TypeScript
- Tailwind CSS
- Lucide Icons

### Backend
- Python 3.11+
- FastAPI
- Whisper AI (for transcription)
- yt-dlp (for YouTube downloads)
- FFmpeg (for audio processing)

## Prerequisites

- Node.js 18+ and npm
- Python 3.11+
- FFmpeg on your PATH (install via brew on macOS or apt on Linux). On Windows, add it to your PATH or place `ffmpeg.exe` and `ffprobe.exe` in `backend/app`; they are not included in this repository
- OpenAI API key (optional, required only for AI summary generation feature)

## Setup

### Backend Setup

1. Create and activate a virtual environment:
```bash
cd backend
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Unix or MacOS:
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. (Optional) Configure OpenAI API key for summary feature:
```bash
# Create a .env file in the backend directory
echo "OPENAI_API_KEY=your_api_key_here" > .env
```

4. Start the backend server:
```bash
cd app
python main.py
```
The backend will be available at `http://localhost:8001`

5. (Optional) Run the backend tests from the `backend` directory:
```bash
pip install -r requirements-dev.txt
pytest
```

### Frontend Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Start the development server:
```bash
npm run dev
```
The frontend will be available at `http://localhost:3000`

## Usage

1. Open `http://localhost:3000` in your browser
2. Select your preferred language (or use auto-detect)
3. Choose between:
   - **Local File**: Upload an audio/video file from your device
   - **Online URL**: Paste a YouTube URL
4. Click "Try FREE transcription"
5. Wait for the transcription to complete
6. View your results:
   - Full transcription text
   - AI-generated summary (3 key bullet points)
7. Actions available:
   - **Copy to Clipboard**: Copy the full transcription
   - **Save as Text**: Download the transcription as a .txt file
   - **Clear**: Start a new transcription

### Supported Languages

The application supports 10+ languages with auto-detection:
- English
- Portuguese (Português)
- Spanish (Español)
- French (Français)
- German (Deutsch)
- Italian (Italiano)
- Japanese (日本語)
- Korean (한국어)
- Chinese (中文)
- Russian (Русский)

## Project Structure

```
speech-flow-ai/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application with all API endpoints
│   │   ├── ffmpeg.exe        # FFmpeg executable (Windows, optional, not in the repo)
│   │   ├── ffprobe.exe       # FFprobe executable (Windows, optional, not in the repo)
│   │   └── temp_audio/       # Temporary audio storage (auto-created)
│   ├── tests/                # Backend tests (pytest)
│   ├── requirements.txt      # Python dependencies
│   ├── requirements-dev.txt  # Test dependencies
│   ├── .env                  # Environment variables (OpenAI API key)
│   └── venv/                 # Python virtual environment
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx      # Main page with transcription UI
│   │   │   ├── layout.tsx    # Root layout
│   │   │   └── globals.css   # Global styles (dark theme)
│   │   └── ...
│   ├── package.json
│   └── ...
└── README.md
```

## API Endpoints

### Transcription Endpoints
- **POST /api/transcribe**
  - Accepts: YouTube URL, optional language parameter
  - Returns: Transcription text and ID
  - Used for: Transcribing YouTube videos

- **POST /api/transcribe-file**
  - Accepts: Audio/video file upload, optional language parameter
  - Returns: Transcription text and ID
  - Used for: Transcribing local files
  - Supports: Multiple audio/video formats (mp3, wav, m4a, mp4, etc.)

### Summary Endpoint
- **POST /api/summarize**
  - Accepts: Transcription text, optional language parameter
  - Returns: 3 key bullet points summarizing the content
  - Requires: OpenAI API key configured
  - Uses: GPT-3.5-turbo for intelligent summarization

### Status Endpoint
- **GET /api/transcription/{id}**
  - Get transcription status and result
  - Returns: Status and transcription text if available

## Notes

- The application uses FFmpeg for audio processing. The backend looks for it on your PATH first, then in `backend/app` (see Prerequisites)
- Transcriptions are processed locally using Whisper AI
- Temporary audio files are automatically cleaned up after processing
- The application supports multiple languages (auto-detected by Whisper)

## License

MIT License 