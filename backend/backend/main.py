
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pathlib import Path
import shutil
import uuid
import os
from database import create_tables
from auth import router as auth_router
from pydantic import BaseModel, Field
from video_processor import process_video
from ai_engine import detect_highlights
from shorts_generator import generate_shorts
from caption_engine import generate_captions, CAPTION_DIR
from metadata_generator import generate_metadata
from thumbnail_generator import generate_thumbnail, THUMBNAIL_DIR
from audio_engine import mix_background_music, UPLOAD_DIR
from project_routes import router as project_router

app = FastAPI(
    title="Gaming AI Studio API",
    description="Multiple Games AI Video Editing Backend",
    version="1.0.0"
)
create_tables()
app.include_router(auth_router)
# CORS: Frontend connection
app.include_router(project_router)

class TrimRequest(BaseModel):
    file_id: str
    start: float = Field(ge=0)
    duration: float = Field(gt=0, le=600)
    ratio: str = "9:16"
    resolution: str = "720p"


@app.post("/process/trim")
def trim_video(data: TrimRequest):
    try:
        output_path = process_video(
            file_id=data.file_id,
            start=data.start,
            duration=data.duration,
            ratio=data.ratio,
            resolution=data.resolution
        )

        return {
            "status": "completed",
            "message": "Video processing completed",
            "filename": output_path.name,
            "download_url": f"/files/{output_path.name}"
        }

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024

SUPPORTED_GAMES = [
    "BGMI",
    "PUBG Mobile",
    "Free Fire",
    "GTA V",
    "Call of Duty",
    "Valorant",
    "Minecraft",
    "Other"
]


@app.get("/")
def home():
    return {
        "status": "online",
        "message": "Welcome to Gaming AI Studio",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {
        "server": "running",
        "video_engine": "not connected yet",
        "ai_engine": "not connected yet"
    }


@app.get("/games")
def get_games():
    return {
        "supported_games": SUPPORTED_GAMES
    }


@app.get("/features")
def get_features():
    return {
        "features": [
            "AI Highlight Detection",
            "Automatic Shorts Maker",
            "9:16 Video",
            "16:9 Video",
            "Auto Fit",
            "Manual Video Editing",
            "Thumbnail Generator",
            "Caption Generator",
            "Hashtag Generator",
            "Music Editor",
            "720p Export",
            "1080p Export",
            "MP4 Export"
        ]
    }


@app.post("/upload")
async def upload_video(video: UploadFile = File(...)):
    allowed_extensions = {
        ".mp4", ".mov", ".mkv", ".webm", ".avi"
    }

    extension = Path(video.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video format"
        )

    file_id = str(uuid.uuid4())
    destination = UPLOAD_DIR / f"{file_id}{extension}"

    total_size = 0

    try:
        with destination.open("wb") as buffer:
            while True:
                chunk = await video.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Video exceeds 2GB limit"
                    )

                buffer.write(chunk)

    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    finally:
        await video.close()

    return {
        "status": "uploaded",
        "file_id": file_id,
        "filename": video.filename,
        "size_bytes": total_size,
        "message": "Video uploaded successfully"
    }


@app.get("/files/{filename}")
def download_file(filename: str):
    safe_name = Path(filename).name
    file_path = OUTPUT_DIR / safe_name

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    return FileResponse(file_path)


@app.get("/ai/status")
def ai_status():
    return {
        "engine": "Multiple Games AI",
        "status": "setup_pending",
        "message": "AI models will be connected in upcoming steps"
  }
  
class HighlightRequest(BaseModel):
    file_id: str
    max_highlights: int = 10
    clip_duration: float = 20
    sample_interval: float = 1


@app.post("/ai/highlights")
def analyze_highlights(data: HighlightRequest):
    try:
        result = detect_highlights(
            file_id=data.file_id,
            max_highlights=data.max_highlights,
            clip_duration=data.clip_duration,
            sample_interval=data.sample_interval
        )

        return {
            "status": "analysis_completed",
            "result": result
        }

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


class ShortsRequest(BaseModel):
    file_id: str
    highlights: list
    ratio: str = "9:16"
    resolution: str = "720p"


@app.post("/ai/generate-shorts")
def create_shorts(data: ShortsRequest):
    try:
        result = generate_shorts(
            file_id=data.file_id,
            highlights=data.highlights,
            ratio=data.ratio,
            resolution=data.resolution
        )
        return result

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


class CaptionRequest(BaseModel):
    file_id: str
    language: str = "auto"


@app.post("/ai/captions")
def create_captions(data: CaptionRequest):
    try:
        result = generate_captions(
            file_id=data.file_id,
            language=data.language
        )

        caption_path = CAPTION_DIR / result["caption_file"]

        return FileResponse(
            path=caption_path,
            media_type="application/x-subrip",
            filename=result["caption_file"]
        )

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


class MetadataRequest(BaseModel):
    game: str
    topic: str
    language: str = "en"


@app.post("/ai/metadata")
def create_metadata(data: MetadataRequest):
    try:
        result = generate_metadata(
            game=data.game,
            topic=data.topic,
            language=data.language
        )
        return {
            "status": "completed",
            "metadata": result
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
        
    
class ThumbnailRequest(BaseModel):
    title: str
    game: str


@app.post("/ai/thumbnail")
def create_thumbnail(data: ThumbnailRequest):
    try:
        filename = generate_thumbnail(
            title=data.title,
            game=data.game
        )

        thumbnail_path = THUMBNAIL_DIR / filename

        return FileResponse(
            path=thumbnail_path,
            media_type="image/jpeg",
            filename=filename
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
        
     
@app.post("/upload/music")
async def upload_music(audio: UploadFile = File(...)):
    allowed = {".mp3", ".wav", ".m4a", ".aac"}
    extension = Path(audio.filename or "").suffix.lower()

    if extension not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format"
        )

    file_id = str(uuid.uuid4())
    destination = UPLOAD_DIR / f"{file_id}{extension}"

    total_size = 0
    max_audio_size = 100 * 1024 * 1024

    try:
        with destination.open("wb") as buffer:
            while True:
                chunk = await audio.read(1024 * 1024)
                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > max_audio_size:
                    raise HTTPException(
                        status_code=413,
                        detail="Audio exceeds 100MB limit"
                    )

                buffer.write(chunk)

    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    finally:
        await audio.close()

    return {
        "status": "uploaded",
        "audio_id": file_id,
        "filename": audio.filename
    }


class AudioMixRequest(BaseModel):
    video_id: str
    audio_id: str
    music_volume: float = Field(default=0.25, ge=0, le=1)
    original_volume: float = Field(default=1.0, ge=0, le=1)


@app.post("/audio/mix")
def create_audio_mix(data: AudioMixRequest):
    try:
        output_path = mix_background_music(
            video_id=data.video_id,
            audio_id=data.audio_id,
            music_volume=data.music_volume,
            original_volume=data.original_volume
        )

        return {
            "status": "completed",
            "filename": output_path.name,
            "download_url": f"/files/{output_path.name}"
        }

    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


