
from video_processor import process_video

def generate_shorts(
    file_id: str,
    highlights: list,
    ratio: str = "9:16",
    resolution: str = "720p"
):
    if not highlights:
        raise ValueError("No highlights provided")

    if len(highlights) > 30:
        raise ValueError("Maximum 30 shorts allowed")

    shorts = []

    for index, item in enumerate(highlights, start=1):
        start = float(item["start"])
        end = float(item["end"])
        duration = end - start

        if start < 0 or duration < 1 or duration > 600:
            continue

        output_path = process_video(
            file_id=file_id,
            start=start,
            duration=duration,
            ratio=ratio,
            resolution=resolution
        )

        shorts.append({
            "short_number": index,
            "start": start,
            "end": end,
            "duration": round(duration, 2),
            "filename": output_path.name,
            "download_url": f"/files/{output_path.name}"
        })

    return {
        "status": "completed",
        "total_shorts": len(shorts),
        "shorts": shorts
    }
  
