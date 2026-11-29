
import shutil
import subprocess
import uuid
from pathlib import Path

from video_processor import find_uploaded_video

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

def find_audio_file(audio_id: str) -> Path:
    try:
        safe_id = str(uuid.UUID(audio_id))
    except ValueError:
        raise ValueError("Invalid audio ID")

    matches = [
        path for path in UPLOAD_DIR.glob(safe_id + ".*")
        if path.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac"}
    ]

    if not matches:
        raise FileNotFoundError("Background music not found")

    return matches[0]


def mix_background_music(
    video_id: str,
    audio_id: str,
    music_volume: float = 0.25,
    original_volume: float = 1.0
):
    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError("FFmpeg is not installed on the server")

    if not 0 <= music_volume <= 1:
        raise ValueError("Music volume must be between 0 and 1")

    if not 0 <= original_volume <= 1:
        raise ValueError("Original volume must be between 0 and 1")

    video_path = find_uploaded_video(video_id)
    audio_path = find_audio_file(audio_id)

    output_name = str(uuid.uuid4()) + ".mp4"
    output_path = OUTPUT_DIR / output_name

    command = [
        ffmpeg, "-y",
        "-i", str(video_path),
        "-stream_loop", "-1",
        "-i", str(audio_path),
        "-filter_complex",
        (
            f"[0:a]volume={original_volume}[original];"
            f"[1:a]volume={music_volume}[music];"
            "[original][music]amix=inputs=2:duration=first:dropout_transition=2[audio]"
        ),
        "-map", "0:v:0",
        "-map", "[audio]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path)
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=1800
        )

        if result.returncode != 0:
            raise RuntimeError(
                "Audio mixing failed: " + result.stderr[-1200:]
            )

        if not output_path.exists() or output_path.stat().st_size == 0:
            raise RuntimeError("Audio output was not created")

        return output_path

    except Exception:
        if output_path.exists():
            output_path.unlink()
        raise
      
