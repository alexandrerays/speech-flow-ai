from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from typing import Optional
import logging
import whisper
import yt_dlp
import os
import uuid
import tempfile
import shutil
import subprocess
import openai
from dotenv import load_dotenv
from openai import AsyncOpenAI
import time
import certifi
import ssl
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_ffmpeg():
    """Check if ffmpeg is available in the system."""
    # Get the directory where the script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ffmpeg_path = os.path.join(script_dir, 'ffmpeg.exe')
    ffprobe_path = os.path.join(script_dir, 'ffprobe.exe')
    
    if not os.path.exists(ffmpeg_path) or not os.path.exists(ffprobe_path):
        logger.error(f"""
ffmpeg.exe and/or ffprobe.exe not found in {script_dir}. Please ensure both files are present in the backend/app directory.
""")
        return False
        
    try:
        # Test ffmpeg using the full path
        subprocess.run([ffmpeg_path, '-version'], capture_output=True, check=True)
        logger.info("ffmpeg is available and working")
        return True
    except (subprocess.SubprocessError, FileNotFoundError) as e:
        logger.error(f"Error running ffmpeg: {str(e)}")
        return False

# Create a dedicated temp directory for audio files
TEMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_audio")
os.makedirs(TEMP_DIR, exist_ok=True)
logger.info(f"Using temporary directory: {TEMP_DIR}")

# Check for ffmpeg at startup
if not check_ffmpeg():
    logger.warning("The application will not work correctly without ffmpeg!")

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

client = AsyncOpenAI()

class TranscriptionRequest(BaseModel):
    youtube_url: HttpUrl
    language: Optional[str] = "auto"

class TranscriptionResponse(BaseModel):
    transcription_id: str
    status: str
    text: Optional[str] = None
    error: Optional[str] = None

class SummaryRequest(BaseModel):
    text: str

@app.get("/")
async def root():
    return {"message": "Welcome to LyricsAI API"}

@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe_video(request: TranscriptionRequest):
    temp_id = str(uuid.uuid4())
    audio_path = os.path.join(TEMP_DIR, f"{temp_id}.mp3")
    temp_audio_path = audio_path + ".mp3"  # yt-dlp adds an extra .mp3
    logger.info(f"Starting transcription for URL: {request.youtube_url}")
    logger.info(f"Audio will be saved to: {audio_path}")
    logger.info(f"Temp audio path (with double extension): {temp_audio_path}")
    
    # Clean up any existing temp files
    for file in os.listdir(TEMP_DIR):
        try:
            os.remove(os.path.join(TEMP_DIR, file))
            logger.info(f"Cleaned up old temp file: {file}")
        except Exception as e:
            logger.warning(f"Failed to clean up old temp file {file}: {str(e)}")

    # Custom logger for yt-dlp
    class YTDLLogger:
        def debug(self, msg):
            logger.debug(f"yt-dlp debug: {msg}")
        def warning(self, msg):
            logger.warning(f"yt-dlp warning: {msg}")
        def error(self, msg):
            logger.error(f"yt-dlp error: {msg}")

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': audio_path,
        'quiet': False,
        'verbose': True,
        'logger': YTDLLogger(),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'ffmpeg_location': os.path.dirname(os.path.abspath(__file__)),
        'no_check_certificate': True,  # Add this to bypass SSL certificate issues
        'ignoreerrors': False,  # Make sure we get errors
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        },
    }

    try:
        logger.info(f"Initializing yt-dlp with ffmpeg location: {ydl_opts['ffmpeg_location']}")
        logger.info(f"Full ffmpeg path: {os.path.join(ydl_opts['ffmpeg_location'], 'ffmpeg.exe')}")
        logger.info(f"Full ffprobe path: {os.path.join(ydl_opts['ffmpeg_location'], 'ffprobe.exe')}")
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            logger.info("Starting download...")
            try:
                # First, try to extract info to validate the URL
                logger.info("Extracting video info...")
                info = ydl.extract_info(str(request.youtube_url), download=False)
                logger.info(f"Video info extracted successfully. Title: {info.get('title', 'Unknown')}")
                logger.info(f"Available formats: {[f['format_id'] for f in info.get('formats', [])]}")
                
                # Then proceed with download
                logger.info("Downloading audio...")
                logger.info(f"Target audio path: {audio_path}")
                ydl.download([str(request.youtube_url)])
                
                # Check for both possible file paths
                if os.path.exists(temp_audio_path):
                    logger.info(f"Found file with double extension: {temp_audio_path}")
                    # Rename the file to remove the extra .mp3
                    os.rename(temp_audio_path, audio_path)
                    logger.info(f"Renamed {temp_audio_path} to {audio_path}")
                elif os.path.exists(audio_path):
                    logger.info(f"Found file with single extension: {audio_path}")
                else:
                    logger.error(f"Audio file not found at either path: {audio_path} or {temp_audio_path}")
                    # List contents of temp directory
                    temp_contents = os.listdir(TEMP_DIR)
                    logger.error(f"Contents of temp directory: {temp_contents}")
                    raise Exception(f"Audio file was not created at {audio_path}")
                
                file_size = os.path.getsize(audio_path)
                if file_size == 0:
                    raise Exception("Downloaded audio file is empty")
                    
                logger.info(f"Audio downloaded successfully. File size: {file_size} bytes")
                
            except yt_dlp.utils.DownloadError as e:
                logger.error(f"yt-dlp download error: {str(e)}")
                raise HTTPException(status_code=400, detail=f"Download failed: {str(e)}")
            except Exception as e:
                logger.error(f"Unexpected error during download: {str(e)}")
                raise HTTPException(status_code=500, detail=f"Error during download: {str(e)}")
                
    except Exception as e:
        logger.error(f"Error in yt-dlp process: {str(e)}")
        if os.path.exists(audio_path):
            try:
                os.remove(audio_path)
                logger.info("Cleaned up failed download")
            except Exception as cleanup_error:
                logger.warning(f"Failed to clean up after download error: {str(cleanup_error)}")
        raise HTTPException(status_code=500, detail=f"Error downloading audio: {str(e)}")

    try:
        logger.info("Loading Whisper model...")
        model = whisper.load_model("base")
        logger.info("Starting transcription...")
        result = model.transcribe(audio_path)
        text = result["text"]
        logger.info("Transcription completed successfully")
    except Exception as e:
        logger.error(f"Error during transcription: {str(e)}")
        if os.path.exists(audio_path):
            logger.info(f"Audio file exists at transcription time. Size: {os.path.getsize(audio_path)} bytes")
        else:
            logger.error(f"Audio file does not exist at transcription time: {audio_path}")
        raise HTTPException(status_code=500, detail=f"Error during transcription: {str(e)}")
    finally:
        if os.path.exists(audio_path):
            try:
                os.remove(audio_path)
                logger.info("Temporary audio file cleaned up")
            except Exception as e:
                logger.warning(f"Failed to clean up temporary file: {str(e)}")

    return TranscriptionResponse(
        transcription_id=temp_id,
        status="completed",
        text=text
    )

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

@app.post("/api/summarize")
async def generate_summary(request: SummaryRequest):
    try:
        if not openai.api_key and not os.getenv("OPENAI_API_KEY"):
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")

        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that creates concise summaries. Create a summary with exactly 3 bullet points, each focusing on a key point from the text. Keep each bullet point clear and informative."},
                {"role": "user", "content": f"Please summarize this text in exactly 3 bullet points:\n\n{request.text}"}
            ],
            temperature=0.7,
            max_tokens=150
        )

        summary_text = response.choices[0].message.content.strip()

        # Split into bullet points and clean up
        bullet_points = [point.strip().lstrip('•-* ') for point in summary_text.split('\n') if point.strip()]
        bullet_points = bullet_points[:3]
        while len(bullet_points) < 3:
            bullet_points.append("")

        return {"summary": bullet_points}

    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        logging.error(f"Error generating summary: {str(e)}\n{tb}")
        raise HTTPException(status_code=500, detail=f"Failed to generate summary: {str(e)}\n{tb}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 