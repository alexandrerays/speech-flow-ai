# LyricsAI

An AI-powered web application that transcribes songs from YouTube videos into text, supporting multiple languages. Built with modern technologies and AI engineering practices.

## Features

- YouTube video URL input for song transcription
- Multi-language support for transcription
- Real-time transcription status updates
- Modern, responsive UI
- Caching system for faster repeated transcriptions
- User authentication and saved transcriptions

## Tech Stack

### Frontend
- TypeScript
- Next.js 14
- React
- Tailwind CSS
- YouTube Player API

### Backend
- Python FastAPI
- OpenAI Whisper
- yt-dlp
- FFmpeg

### Infrastructure
- Docker
- PostgreSQL
- Redis

## Project Structure

```
lyrics-ai/
├── frontend/           # Next.js frontend application
├── backend/           # FastAPI backend service
├── docker/           # Docker configuration files
└── docs/            # Project documentation
```

## Getting Started

### Prerequisites
- Node.js 18+
- Python 3.10+
- Docker and Docker Compose
- FFmpeg

### Development Setup

1. Clone the repository
2. Set up environment variables (see `.env.example` files in both frontend and backend)
3. Install dependencies:
   ```bash
   # Frontend
   cd frontend
   npm install

   # Backend
   cd backend
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   pip install -r requirements.txt
   ```
4. Start the development servers:
   ```bash
   # Frontend
   cd frontend
   npm run dev

   # Backend
   cd backend
   uvicorn app.main:app --reload
   ```

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. 