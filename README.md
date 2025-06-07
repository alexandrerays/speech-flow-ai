# LyricsAI - Audio Transcription Service

A modern web application that transcribes audio from YouTube videos into text using AI. Built with TypeScript (Next.js) for the frontend and Python (FastAPI) for the backend.

## Features

- 🎯 YouTube video transcription
- 🎨 Modern, responsive UI
- 🔄 Real-time transcription status updates
- 💾 Save transcriptions as text files
- 🎵 Supports multiple audio formats
- 🌐 Cross-platform compatibility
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
- FFmpeg (included in the backend/app directory)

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

3. Start the backend server:
```bash
cd app
python main.py
```
The backend will be available at `http://localhost:8000`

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
2. Choose between:
   - Uploading a local audio/video file
   - Pasting a YouTube URL
3. Click "Try FREE transcription"
4. Wait for the transcription to complete
5. View the transcription result
6. Optionally:
   - Save the transcription as a text file
   - Clear the transcription to start over

## Project Structure

```
lyrics-ai/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application
│   │   ├── ffmpeg.exe        # FFmpeg executable
│   │   ├── ffprobe.exe       # FFprobe executable
│   │   └── temp_audio/       # Temporary audio storage
│   ├── requirements.txt      # Python dependencies
│   └── venv/                 # Python virtual environment
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx      # Main page component
│   │   │   ├── layout.tsx    # Root layout
│   │   │   └── globals.css   # Global styles
│   │   └── ...
│   ├── package.json
│   └── ...
└── README.md
```

## API Endpoints

- `POST /api/transcribe`
  - Accepts YouTube URL
  - Returns transcription text
- `GET /api/transcription/{id}`
  - Get transcription status and result

## Notes

- The application uses FFmpeg for audio processing, which is included in the backend/app directory
- Transcriptions are processed locally using Whisper AI
- Temporary audio files are automatically cleaned up after processing
- The application supports multiple languages (auto-detected by Whisper)

## License

MIT License 