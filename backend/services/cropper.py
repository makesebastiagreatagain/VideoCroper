"""
Video cropping service: cuts a segment from a source video and exports it
as a 9:16 vertical video (1080×1920 default) using FFmpeg.

Smart crop strategy
-------------------
1. Analyse a few frames of the segment with OpenCV to detect the primary
   region of interest (face/motion centre).
2. Compute a horizontal crop offset so that the subject stays centred.
3. Fall back to centre-crop if OpenCV analysis fails.

FFmpeg pipeline
---------------
  - trim + seek to segment
  - crop filter: take a 9:16 slice of the widest 16:9 source
  - scale to 1080×1920
  - x264 CRF 23, AAC 192k
"""
from __future__ import annotations

import subprocess
import os
from pathlib import Path

from services.downloader import _subprocess_env


# ──────────────────────────── smart crop helpers ──────────────────────

def _detect_subject_x_offset(video_path: str, start: float, duration: float, width: int, height: int) -> int:
    """
    Sample a handful of frames from [start, start+duration] and return the
    best horizontal crop offset (left edge) for a 9:16 crop window of width
    `crop_w` centred on the detected subject.

    Falls back to pure centre-crop on any error.
    """
    try:
        import cv2
        import numpy as np

        crop_w = int(height * 9 / 16)  # width of the 9:16 window
        default_x = max(0, (width - crop_w) // 2)

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return default_x

        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        total_frames = int(duration * fps)
        sample_indices = [int(i * total_frames / 5) for i in range(5)]

        # Load face detector
        face_cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        face_cascade = cv2.CascadeClassifier(face_cascade_path)

        x_centers: list[int] = []
        for idx in sample_indices:
            seek_frame = int(start * fps) + idx
            cap.set(cv2.CAP_PROP_POS_FRAMES, seek_frame)
            ret, frame = cap.read()
            if not ret:
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
            if len(faces) > 0:
                # Take the largest face
                largest = max(faces, key=lambda r: r[2] * r[3])
                fx, fy, fw, fh = largest
                x_centers.append(fx + fw // 2)

        cap.release()

        if x_centers:
            avg_x = int(sum(x_centers) / len(x_centers))
            # Centre the crop window on this x
            left = avg_x - crop_w // 2
            left = max(0, min(left, width - crop_w))
            return left

        return default_x

    except Exception:
        crop_w = int(height * 9 / 16)
        return max(0, (width - crop_w) // 2)


def _get_video_dimensions(video_path: str) -> tuple[int, int]:
    """Return (width, height) of the video using ffprobe."""
    import json
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-select_streams", "v:0",
        video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=_subprocess_env())
    info = json.loads(result.stdout)
    stream = info["streams"][0]
    return int(stream["width"]), int(stream["height"])


# ──────────────────────────────── main crop ───────────────────────────

def crop_to_vertical(
    video_path: str,
    start: float,
    end: float,
    output_path: str,
    target_width: int = 1080,
    target_height: int = 1920,
) -> None:
    """
    Crop *video_path* from *start* to *end* seconds into a 9:16 vertical video
    saved at *output_path*.
    """
    duration = end - start
    if duration <= 0:
        raise ValueError(f"Invalid segment: start={start}, end={end}")

    src_w, src_h = _get_video_dimensions(video_path)

    # Compute 9:16 crop dimensions within the source frame
    # The crop height = source height (fill vertically)
    # The crop width  = source_height * 9/16
    crop_h = src_h
    crop_w = int(src_h * 9 / 16)

    # If crop_w > src_w the source is already narrower than 9:16 — pad instead
    if crop_w > src_w:
        # Just use full width and pad with blurred background
        _crop_with_blur_pad(video_path, start, duration, output_path, src_w, src_h, target_width, target_height)
        return

    x_offset = _detect_subject_x_offset(video_path, start, duration, src_w, src_h)

    # Ensure crop_w fits within frame
    if x_offset + crop_w > src_w:
        x_offset = src_w - crop_w

    # FFmpeg crop + scale + encode
    vf = (
        f"crop={crop_w}:{crop_h}:{x_offset}:0,"
        f"scale={target_width}:{target_height}:force_original_aspect_ratio=disable,"
        f"setsar=1"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(start),
        "-i", video_path,
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=_subprocess_env())
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg crop failed:\n{result.stderr[-2000:]}")


def _crop_with_blur_pad(
    video_path: str,
    start: float,
    duration: float,
    output_path: str,
    src_w: int,
    src_h: int,
    target_width: int,
    target_height: int,
) -> None:
    """
    For sources narrower than 9:16: place the original video centred on a
    blurred + scaled version of itself as background (common TikTok style).
    """
    # Scale source to fill 9:16 height, blur it for background
    # Then overlay the unscaled (or aspect-correct scaled) video centred
    vf = (
        f"split=2[bg][fg];"
        f"[bg]scale={target_width}:{target_height}:force_original_aspect_ratio=increase,"
        f"crop={target_width}:{target_height},"
        f"boxblur=20:5[bgblur];"
        f"[fg]scale=-2:{target_height}[fgscaled];"
        f"[bgblur][fgscaled]overlay=(W-w)/2:(H-h)/2"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-ss", str(start),
        "-i", video_path,
        "-t", str(duration),
        "-filter_complex", vf,
        "-c:v", "libx264",
        "-crf", "23",
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=_subprocess_env())
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg blur-pad crop failed:\n{result.stderr[-2000:]}")
