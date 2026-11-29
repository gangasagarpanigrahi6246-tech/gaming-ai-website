
import shutil
import subprocess
import uuid
from pathlib import Path
from faster_whisper import WhisperModel
from video_processor import find_uploaded_video

BASE_DIR = Path(__file__).resolve().parent
CAPTION_DIR = BASE_DIR / "captions"
CAPTION_DIR.mkdir(exist_ok=True)

def generate_captions(file_id: str, language: str = "auto"):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is not installed on the server")

    input_path = find_uploaded_video(file_id)

    model = WhisperModel(
        "tiny",
        device="cpu",
        compute_type="int8"
    )

    selected_language = None if language == "auto" else language

    segments, info = model.transcribe(
        str(input_path),
        language=selected_language,
        vad_filter=True
    )

    lines = []
    for segment in segments:
        start = max(0, int(segment.start))
        end = max(start + 1, int(segment.end))

        def timestamp(seconds):
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60
            return f"{hours:02}:{minutes:02}:{secs:02},000"

        lines.extend([
            str(len(lines) // 4 + 1),
            f"{timestamp(start)} --> {timestamp(end)}",
            segment.text.strip(),
            ""
        ])

    if not lines:
        raise RuntimeError("No speech detected in this video")

    filename = str(uuid.uuid4()) + ".srt"
    output_path = CAPTION_DIR / filename
    output_path.write_text("\n".join(lines), encoding="utf-8")

    return {
        "status": "completed",
        "language_detected": info.language,
        "caption_file": filename,
        "message": "Captions generated successfully"
    }
  
