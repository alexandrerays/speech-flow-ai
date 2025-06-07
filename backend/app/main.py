from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from typing import Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="LyricsAI API",
    description="API for transcribing songs from YouTube videos into text",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TranscriptionRequest(BaseModel):
    youtube_url: HttpUrl
    language: Optional[str] = "auto"

class TranscriptionResponse(BaseModel):
    transcription_id: str
    status: str
    text: Optional[str] = None
    error: Optional[str] = None

@app.get("/")
async def root():
    return {"message": "Welcome to LyricsAI API"}

@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe_video(request: TranscriptionRequest):
    """
    Transcribe a YouTube video to text.
    """
    try:
        # TODO: Implement transcription logic
        # 1. Download video using yt-dlp
        # 2. Extract audio using FFmpeg
        # 3. Transcribe using Whisper
        # 4. Store result in database
        # 5. Return transcription
        
        return TranscriptionResponse(
            transcription_id="temp_id",
            status="processing",
            text=None
        )
    except Exception as e:
        logger.error(f"Transcription error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/transcription/{transcription_id}", response_model=TranscriptionResponse)
async def get_transcription(transcription_id: str):
    """
    Get the status and result of a transcription.
    """
    try:
        # TODO: Implement retrieval logic
        # 1. Check database for transcription
        # 2. Return status and text if available
        
        return TranscriptionResponse(
            transcription_id=transcription_id,
            status="completed",
            text="Sample transcription text"
        )
    except Exception as e:
        logger.error(f"Error retrieving transcription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 