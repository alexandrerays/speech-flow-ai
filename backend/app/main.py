from fastapi import FastAPI, HTTPException, Depends, UploadFile, File as FastAPIFile, Form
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
from dotenv import load_dotenv
from openai import AsyncOpenAI
import time
import certifi
import ssl

# Load environment variables from parent directory
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_ffmpeg():
    """Check if ffmpeg is available in the system."""
    import platform

    # Determine the correct executable name based on OS
    is_windows = platform.system() == 'Windows'
    ffmpeg_name = 'ffmpeg.exe' if is_windows else 'ffmpeg'
    ffprobe_name = 'ffprobe.exe' if is_windows else 'ffprobe'

    # First, check if ffmpeg is available in the system PATH
    try:
        subprocess.run([ffmpeg_name, '-version'], capture_output=True, check=True, timeout=5)
        logger.info("ffmpeg is available in system PATH")
        return True
    except (subprocess.SubprocessError, FileNotFoundError):
        pass

    # If not in PATH, check the script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    ffmpeg_path = os.path.join(script_dir, ffmpeg_name)
    ffprobe_path = os.path.join(script_dir, ffprobe_name)

    if os.path.exists(ffmpeg_path) and os.path.exists(ffprobe_path):
        try:
            subprocess.run([ffmpeg_path, '-version'], capture_output=True, check=True, timeout=5)
            logger.info(f"ffmpeg is available at {ffmpeg_path}")
            return True
        except (subprocess.SubprocessError, FileNotFoundError) as e:
            logger.error(f"Error running ffmpeg: {str(e)}")
            return False

    logger.error(f"""
ffmpeg not found in system PATH or in {script_dir}.
On macOS/Linux, install with: brew install ffmpeg (Mac) or apt-get install ffmpeg (Linux)
On Windows, download ffmpeg.exe and ffprobe.exe to the backend/app directory.
""")
    return False

# Create a dedicated temp directory for audio files
TEMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_audio")
os.makedirs(TEMP_DIR, exist_ok=True)
logger.info(f"Using temporary directory: {TEMP_DIR}")

# Files older than this are leftovers from requests that crashed before their own cleanup.
STALE_TEMP_FILE_SECONDS = 24 * 60 * 60

def cleanup_stale_temp_files(max_age_seconds=STALE_TEMP_FILE_SECONDS):
    """Remove leftover files in TEMP_DIR older than max_age_seconds.

    Files that belong to requests still in progress are newer than the cutoff, so they are kept.
    """
    cutoff = time.time() - max_age_seconds
    for name in os.listdir(TEMP_DIR):
        path = os.path.join(TEMP_DIR, name)
        try:
            if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
                os.remove(path)
                logger.info(f"Cleaned up stale temp file: {name}")
        except OSError as e:
            logger.warning(f"Failed to clean up stale temp file {name}: {str(e)}")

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

# Initialize OpenAI client (optional - only needed for summary feature)
try:
    client = AsyncOpenAI()
    logger.info("OpenAI client initialized successfully")
except Exception as e:
    logger.warning(f"OpenAI client initialization failed: {e}. Summary feature will not work.")
    client = None

class TranscriptionRequest(BaseModel):
    youtube_url: HttpUrl
    language: Optional[str] = None

class TranscriptionResponse(BaseModel):
    transcription_id: str
    status: str
    text: Optional[str] = None
    error: Optional[str] = None

class SummaryRequest(BaseModel):
    text: str
    language: Optional[str] = None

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
    
    # Only remove stale leftovers: other requests may be using files in TEMP_DIR right now.
    cleanup_stale_temp_files()

    # Custom logger for yt-dlp
    class YTDLLogger:
        def debug(self, msg):
            logger.debug(f"yt-dlp debug: {msg}")
        def warning(self, msg):
            logger.warning(f"yt-dlp warning: {msg}")
        def error(self, msg):
            logger.error(f"yt-dlp error: {msg}")

    import platform
    is_windows = platform.system() == 'Windows'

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
        'no_check_certificate': True,
        'ignoreerrors': False,
        'nocheckcertificate': True,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-us,en;q=0.5',
            'Sec-Fetch-Mode': 'navigate',
        },
        'extractor_args': {
            'youtube': {
                'player_client': ['web', 'default'],
            }
        },
    }

    # Only set ffmpeg_location on Windows (where it's in the app directory)
    if is_windows:
        ydl_opts['ffmpeg_location'] = os.path.dirname(os.path.abspath(__file__))

    try:
        if 'ffmpeg_location' in ydl_opts:
            logger.info(f"Initializing yt-dlp with ffmpeg location: {ydl_opts['ffmpeg_location']}")
            logger.info(f"Full ffmpeg path: {os.path.join(ydl_opts['ffmpeg_location'], 'ffmpeg.exe')}")
            logger.info(f"Full ffprobe path: {os.path.join(ydl_opts['ffmpeg_location'], 'ffprobe.exe')}")
        else:
            logger.info("Initializing yt-dlp with system ffmpeg from PATH")
        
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
        logger.info("Loading Whisper model (small for better accuracy)...")
        model = whisper.load_model("small")

        # Use language from request or auto-detect
        lang = None if request.language == "auto" else request.language
        logger.info(f"Starting transcription (language: {lang or 'auto-detect'})...")

        if lang:
            result = model.transcribe(audio_path, language=lang)
        else:
            result = model.transcribe(audio_path)

        text = result["text"]
        detected_language = result.get("language", "unknown")
        logger.info(f"Transcription completed successfully. Detected language: {detected_language}")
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

@app.post("/api/transcribe-file", response_model=TranscriptionResponse)
async def transcribe_file(
    file: UploadFile = FastAPIFile(...),
    language: Optional[str] = Form(None)
):
    """
    Transcribe an uploaded audio or video file.
    Language can be specified (e.g., 'pt' for Portuguese, 'en' for English) or None for auto-detection.
    """
    temp_id = str(uuid.uuid4())

    # Determine file extension
    file_extension = os.path.splitext(file.filename)[1] if file.filename else ".mp3"
    audio_path = os.path.join(TEMP_DIR, f"{temp_id}{file_extension}")

    logger.info(f"Starting transcription for uploaded file: {file.filename}")
    logger.info(f"Audio will be saved to: {audio_path}")

    try:
        # Save uploaded file
        with open(audio_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        file_size = os.path.getsize(audio_path)
        logger.info(f"File saved successfully. Size: {file_size} bytes")

        if file_size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        # Convert to mp3 if not already an audio format that Whisper likes
        converted_path = os.path.join(TEMP_DIR, f"{temp_id}.mp3")
        if file_extension.lower() not in ['.mp3', '.wav', '.m4a']:
            logger.info(f"Converting {file_extension} to mp3...")
            try:
                subprocess.run(
                    ['ffmpeg', '-i', audio_path, '-vn', '-acodec', 'libmp3lame', '-q:a', '2', converted_path],
                    check=True,
                    capture_output=True
                )
                os.remove(audio_path)
                audio_path = converted_path
                logger.info("Conversion completed")
            except subprocess.CalledProcessError as e:
                logger.error(f"FFmpeg conversion failed: {e.stderr.decode()}")
                raise HTTPException(status_code=500, detail="Failed to convert audio file")

        # Transcribe using Whisper
        logger.info("Loading Whisper model (small for better accuracy)...")
        model = whisper.load_model("small")
        logger.info(f"Starting transcription (language: {language or 'auto-detect'})...")

        # Transcribe with language specification
        if language:
            result = model.transcribe(audio_path, language=language)
        else:
            result = model.transcribe(audio_path)

        text = result["text"]
        detected_language = result.get("language", "unknown")
        logger.info(f"Transcription completed successfully. Detected language: {detected_language}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during file transcription: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error during transcription: {str(e)}")
    finally:
        # Clean up temp files
        for temp_file in [audio_path, converted_path if 'converted_path' in locals() else None]:
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                    logger.info(f"Cleaned up: {temp_file}")
                except Exception as e:
                    logger.warning(f"Failed to clean up {temp_file}: {str(e)}")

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
        if client is None:
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")

        if not os.getenv("OPENAI_API_KEY"):
            raise HTTPException(status_code=500, detail="OpenAI API key not configured")

        # Language-specific instruction
        language_names = {
            'pt': 'Portuguese',
            'en': 'English',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'it': 'Italian',
            'ja': 'Japanese',
            'ko': 'Korean',
            'zh': 'Chinese',
            'ru': 'Russian'
        }

        language_instruction = ""
        if request.language and request.language in language_names:
            language_instruction = f" Respond in {language_names[request.language]}."

        system_prompt = f"You are a helpful assistant that creates concise summaries. Create a summary with exactly 3 bullet points, each focusing on a key point from the text. Keep each bullet point clear and informative.{language_instruction}"
        user_prompt = f"Please summarize this text in exactly 3 bullet points:\n\n{request.text}"

        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=200
        )

        summary_text = response.choices[0].message.content.strip()

        # Split into bullet points and clean up
        bullet_points = [point.strip().lstrip('•-* ') for point in summary_text.split('\n') if point.strip()]
        bullet_points = bullet_points[:3]
        while len(bullet_points) < 3:
            bullet_points.append("")

        return {"summary": bullet_points}

    except HTTPException:
        raise
    except Exception:
        # Full details stay in the server log; the client gets a generic message.
        logger.exception("Error generating summary")
        raise HTTPException(status_code=500, detail="Failed to generate summary")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001) 