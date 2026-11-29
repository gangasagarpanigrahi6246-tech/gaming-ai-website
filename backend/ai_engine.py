
import cv2
import numpy as np
from pathlib import Path

from video_processor import find_uploaded_video


def detect_highlights(
    file_id: str,
    sample_interval: float = 1.0,
    max_highlights: int = 10,
    clip_duration: float = 20.0
):
    """
    Generic gaming highlight candidate detector.

    Uses visual motion and scene changes.
    This is not yet a trained kill/headshot classifier.
    """

    if sample_interval < 0.5 or sample_interval > 5:
        raise ValueError("Sample interval must be between 0.5 and 5 seconds")

    if max_highlights < 1 or max_highlights > 30:
        raise ValueError("Maximum highlights must be between 1 and 30")

    if clip_duration < 5 or clip_duration > 60:
        raise ValueError("Clip duration must be between 5 and 60 seconds")

    input_path = find_uploaded_video(file_id)

    cap = cv2.VideoCapture(str(input_path))

    if not cap.isOpened():
        raise RuntimeError("Could not open the uploaded video")

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)

    if not fps or fps <= 0 or not frame_count:
        cap.release()
        raise RuntimeError("Could not read video information")

    total_duration = frame_count / fps

    if total_duration < 2:
        cap.release()
        raise RuntimeError("Video is too short to analyze")

    samples = []
    previous_gray = None
    current_time = 0.0

    try:
        while current_time < total_duration:
            cap.set(cv2.CAP_PROP_POS_MSEC, current_time * 1000)
            success, frame = cap.read()

            if not success:
                break

            small = cv2.resize(frame, (320, 180))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

            motion_score = 0.0
            scene_score = 0.0

            if previous_gray is not None:
                difference = cv2.absdiff(gray, previous_gray)
                motion_score = float(np.mean(difference))

                histogram_a = cv2.calcHist(
                    [previous_gray], [0], None, [32], [0, 256]
                )
                histogram_b = cv2.calcHist(
                    [gray], [0], None, [32], [0, 256]
                )

                cv2.normalize(histogram_a, histogram_a)
                cv2.normalize(histogram_b, histogram_b)

                scene_score = float(
                    cv2.compareHist(
                        histogram_a,
                        histogram_b,
                        cv2.HISTCMP_BHATTACHARYYA
                    )
                )

            samples.append({
                "time": round(current_time, 2),
                "motion_score": motion_score,
                "scene_score": scene_score
            })

            previous_gray = gray
            current_time += sample_interval

    finally:
        cap.release()

    if len(samples) < 2:
        raise RuntimeError("Not enough video frames to analyze")

    motion_values = np.array(
        [item["motion_score"] for item in samples],
        dtype=np.float32
    )

    scene_values = np.array(
        [item["scene_score"] for item in samples],
        dtype=np.float32
    )

    motion_limit = float(np.percentile(motion_values, 75))
    scene_limit = float(np.percentile(scene_values, 85))

    candidates = []

    for item in samples:
        motion = item["motion_score"]
        scene = item["scene_score"]

        if motion < motion_limit and scene < scene_limit:
            continue

        motion_strength = min(motion / 50.0, 1.0)
        scene_strength = min(scene / 0.8, 1.0)

        score = (
            motion_strength * 0.7 +
            scene_strength * 0.3
        )

        candidates.append({
            "time": item["time"],
            "score": round(score * 100, 1),
            "reason": (
                "High visual movement and scene change"
                if scene >= scene_limit and motion >= motion_limit
                else "High visual movement"
                if motion >= motion_limit
                else "Possible scene change"
            )
        })

    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    selected = []

    for candidate in candidates:
        start = max(0, candidate["time"] - clip_duration / 2)
        end = min(total_duration, start + clip_duration)

        overlaps = any(
            not (
                end <= existing["start"]
                or start >= existing["end"]
            )
            for existing in selected
        )

        if overlaps:
            continue

        selected.append({
            "start": round(start, 2),
            "end": round(end, 2),
            "duration": round(end - start, 2),
            "score": candidate["score"],
            "reason": candidate["reason"]
        })

        if len(selected) >= max_highlights:
            break

    return {
        "game": "Generic Gaming Video",
        "video_duration": round(total_duration, 2),
        "analysis_method": "Visual motion and scene-change detection",
        "is_trained_game_ai": False,
        "message": (
            "These are possible highlight moments, "
            "not confirmed kills or headshots."
        ),
        "highlights": sorted(
            selected,
            key=lambda item: item["start"]
        )
      }
      
