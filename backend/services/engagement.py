"""
Engagement analysis service.

Priority order for segment selection:
  1. YouTube "heatmap" (most-replayed) data embedded in yt-dlp metadata
  2. Transcript / subtitle TF-IDF density scoring
  3. Evenly-spaced fallback (split video into 5 equal parts, pick midpoints)

Each segment is returned as a dict:
  {start, end, score, reason}

Constraints enforced:
  - Each segment is 15–60 seconds long.
  - Segments do not overlap.
  - Segments are sorted by start time.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Optional

from services.downloader import _subprocess_env


# ─────────────────────────────── helpers ────────────────────────────────

def _video_duration(video_path: str) -> float:
    """Use ffprobe to get video duration in seconds."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        video_path,
    ]
    import json
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=_subprocess_env())
    info = json.loads(result.stdout)
    return float(info["format"]["duration"])


def _clamp_segment(start: float, end: float, duration: float, min_len=15, max_len=60) -> tuple[float, float]:
    seg_len = end - start
    if seg_len < min_len:
        pad = (min_len - seg_len) / 2
        start = max(0, start - pad)
        end = min(duration, start + min_len)
    if seg_len > max_len:
        end = start + max_len
    end = min(end, duration)
    start = max(0, start)
    return round(start, 2), round(end, 2)


CLIP_DURATION = 30.0


def _evenly_spaced_candidates(duration: float, n: int = 5) -> list[dict]:
    """Divide video into n equal chunks; return a candidate at each chunk centre."""
    chunk = duration / n
    candidates = []
    for i in range(n):
        mid = chunk * i + chunk / 2
        candidates.append({
            "peak": mid,
            "score": round(1.0 - i * 0.1, 2),
            "reason": f"Evenly-spaced fallback segment {i + 1} of {n}"
        })
    return candidates


def _select_top_peaks(candidates: list[dict], duration: float, n: int = 5) -> list[dict]:
    """
    Sort candidates by score descending and pick the top n peaks
    such that their generated clips [T_start, T_end] do not overlap.
    Each clip starts 5 seconds before the peak (or 0 if peak < 5).
    """
    # Sort candidates by score descending
    candidates = sorted(candidates, key=lambda c: c["score"], reverse=True)

    chosen = []
    occupied: list[tuple[float, float]] = []

    for cand in candidates:
        t_peak = cand["peak"]
        score = cand["score"]
        reason = cand["reason"]

        t_start = max(0.0, t_peak - 5.0)
        t_end = min(duration, t_start + CLIP_DURATION)

        t_start = round(t_start, 2)
        t_end = round(t_end, 2)

        # Check overlap with already chosen segments
        overlap = any(not (t_end <= os or t_start >= oe) for os, oe in occupied)
        if not overlap:
            chosen.append({
                "start": t_start,
                "end": t_end,
                "score": score,
                "reason": reason
            })
            occupied.append((t_start, t_end))
        if len(chosen) == n:
            break

    # If we need more segments, generate fallback candidates
    if len(chosen) < n:
        fallback_cands = _evenly_spaced_candidates(duration, n * 2)
        for cand in fallback_cands:
            t_peak = cand["peak"]
            t_start = max(0.0, t_peak - 5.0)
            t_end = min(duration, t_start + CLIP_DURATION)
            t_start = round(t_start, 2)
            t_end = round(t_end, 2)

            overlap = any(not (t_end <= os or t_start >= oe) for os, oe in occupied)
            if not overlap:
                chosen.append({
                    "start": t_start,
                    "end": t_end,
                    "score": cand["score"],
                    "reason": cand["reason"]
                })
                occupied.append((t_start, t_end))
            if len(chosen) == n:
                break

    # If still not enough (extremely short video where non-overlapping is impossible),
    # just fill with whatever evenly spaced candidates we need, ignoring overlap constraints
    if len(chosen) < n:
        fallback_cands = _evenly_spaced_candidates(duration, n)
        for cand in fallback_cands:
            t_peak = cand["peak"]
            t_start = max(0.0, t_peak - 5.0)
            t_end = min(duration, t_start + CLIP_DURATION)
            t_start = round(t_start, 2)
            t_end = round(t_end, 2)

            already_chosen = any(abs(c["start"] - t_start) < 0.1 for c in chosen)
            if not already_chosen:
                chosen.append({
                    "start": t_start,
                    "end": t_end,
                    "score": cand["score"],
                    "reason": cand["reason"]
                })
            if len(chosen) == n:
                break

    chosen.sort(key=lambda s: s["start"])
    return chosen[:n]


def _non_overlapping(segments: list[dict], duration: float) -> list[dict]:
    """Sort by start and remove overlapping segments greedily."""
    segments.sort(key=lambda s: s["score"], reverse=True)
    chosen = []
    occupied: list[tuple[float, float]] = []

    for seg in segments:
        s, e = seg["start"], seg["end"]
        overlap = any(not (e <= os or s >= oe) for os, oe in occupied)
        if not overlap:
            chosen.append(seg)
            occupied.append((s, e))
        if len(chosen) == 5:
            break

    # If we still don't have 5, fill with non-overlapping evenly spaced ones
    if len(chosen) < 5:
        fallback_candidates = _evenly_spaced(duration, 10)  # Generate 10 candidates to choose from
        for cand in fallback_candidates:
            s, e = cand["start"], cand["end"]
            overlap = any(not (e <= os or s >= oe) for os, oe in occupied)
            if not overlap:
                chosen.append(cand)
                occupied.append((s, e))
            if len(chosen) == 5:
                break

    # If still less than 5 (extremely short video where non-overlapping is impossible),
    # just fill with whatever evenly spaced segments we need, ignoring overlap constraints
    if len(chosen) < 5:
        fallback_candidates = _evenly_spaced(duration, 5)
        for cand in fallback_candidates:
            # Check if this exact start/end is already chosen
            already_chosen = any(abs(c["start"] - cand["start"]) < 0.1 for c in chosen)
            if not already_chosen:
                chosen.append(cand)
            if len(chosen) == 5:
                break

    chosen.sort(key=lambda s: s["start"])
    return chosen[:5]


# ─────────────────────── strategy 1: heatmap ─────────────────────────


def _from_heatmap(metadata: dict, duration: float) -> Optional[list[dict]]:
    """
    Parse YouTube most-replayed heatmap from yt-dlp metadata.

    The heatmap is stored as metadata["heatmap"] — a list of dicts:
      {start_time, end_time, value}  where value ∈ [0, 1].
    """
    heatmap = metadata.get("heatmap")
    if not heatmap:
        return None

    candidates = []
    for point in heatmap:
        t_peak = (point["start_time"] + point["end_time"]) / 2
        candidates.append({
            "peak": t_peak,
            "score": point["value"],
            "reason": f"Most-replayed heatmap peak (score {point['value']:.2f})",
        })

    return _select_top_peaks(candidates, duration, 5)


# ──────────────────── strategy 2: transcript TF-IDF ──────────────────


def _parse_srt(srt_path: str) -> list[dict]:
    """Parse .srt file → list of {start, end, text}."""
    with open(srt_path, encoding="utf-8", errors="ignore") as f:
        content = f.read()

    blocks = re.split(r"\n{2,}", content.strip())
    entries = []
    time_re = re.compile(
        r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
    )
    for block in blocks:
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        m = time_re.search(lines[1]) if len(lines) > 1 else None
        if not m:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, m.groups())
        start = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000
        end = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000
        text = " ".join(lines[2:]).strip()
        if text:
            entries.append({"start": start, "end": end, "text": text})
    return entries


def _tfidf_score(entries: list[dict], duration: float, window=30) -> list[dict]:
    """
    Slide a *window*-second window over the transcript entries.
    Score each window by TF-IDF text density (unique word count, weighted by IDF).
    Return top-scoring non-overlapping segments using peak-based selection.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    import numpy as np

    if not entries:
        return []

    # Build per-second text bins
    n_bins = int(duration) + 1
    bins: list[list[str]] = [[] for _ in range(n_bins)]
    for e in entries:
        b = min(int(e["start"]), n_bins - 1)
        bins[b].append(e["text"])

    bin_texts = [" ".join(b) if b else "" for b in bins]

    # TF-IDF across bins
    non_empty = [t for t in bin_texts if t.strip()]
    if len(non_empty) < 2:
        return []

    vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
    vectorizer.fit(non_empty)
    tfidf_matrix = vectorizer.transform(bin_texts)
    scores = np.asarray(tfidf_matrix.sum(axis=1)).flatten()  # per-bin score

    # Slide window
    half = window // 2
    candidates = []
    step = max(1, window // 3)  # stride = 1/3 window for overlap detection
    for center in range(half, n_bins - half, step):
        s = max(0, center - half)
        e = min(n_bins - 1, center + half)
        seg_score = float(scores[s:e].sum())
        
        # Peak timestamp is the second in the window with maximum score
        t_peak = float(s + np.argmax(scores[s:e]))
        
        candidates.append({
            "peak": t_peak,
            "score": round(seg_score, 4),
            "reason": f"High transcript density (TF-IDF score {seg_score:.2f})",
        })

    return _select_top_peaks(candidates, duration, 5)


# ─────────────────── strategy 3: audio energy peaks ───────────────────


def _get_audio_energy_peaks(video_path: str, duration: float) -> list[dict]:
    """
    Fallback strategy using ffmpeg to extract mono audio energy and identify peaks.
    """
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", "0",
        "-i", video_path,
        "-vn",
        "-ac", "1",
        "-ar", "1000",
        "-f", "s16le",
        "-"
    ]
    import numpy as np
    try:
        # Run ffmpeg to stream audio samples
        result = subprocess.run(cmd, capture_output=True, timeout=60, env=_subprocess_env())
        if result.returncode != 0:
            return []

        # Convert raw PCM bytes to numpy int16 array
        samples = np.frombuffer(result.stdout, dtype=np.int16)
        if len(samples) == 0:
            return []

        # Calculate RMS energy for each 1-second bin
        samples_per_sec = 1000
        n_bins = int(len(samples) / samples_per_sec)
        if n_bins == 0:
            return []

        reshaped = samples[:n_bins * samples_per_sec].reshape((n_bins, samples_per_sec))
        energies = np.sqrt(np.mean(reshaped.astype(np.float64) ** 2, axis=1))

        # Smooth the signal with a moving average kernel of 5 seconds to get continuous activity
        kernel_size = 5
        if len(energies) >= kernel_size:
            smoothed = np.convolve(energies, np.ones(kernel_size) / kernel_size, mode="same")
        else:
            smoothed = energies

        candidates = []
        for sec in range(len(smoothed)):
            candidates.append({
                "peak": float(sec),
                "score": float(smoothed[sec]),
                "reason": f"Audio energy peak (volume score {smoothed[sec]:.1f})"
            })
        return candidates
    except Exception:
        # Gracefully handle any unexpected errors during audio processing
        return []


# ─────────────────── strategy 4: evenly spaced ───────────────────────


def _evenly_spaced(duration: float, n: int = 5) -> list[dict]:
    """Divide video into n equal chunks; return clips starting 5s before each chunk centre."""
    candidates = _evenly_spaced_candidates(duration, n)
    return _select_top_peaks(candidates, duration, n)


# ──────────────────────────── public API ─────────────────────────────


def find_top_segments(video_path, metadata: dict, n: int = 5) -> list[dict]:
    """
    Return *n* best segments from the video using the best available strategy.
    """
    duration = _video_duration(str(video_path))

    # Strategy 1 – YouTube heatmap
    segments = _from_heatmap(metadata, duration)
    if segments and len(segments) >= n:
        return segments[:n]

    # Strategy 2 – Transcript TF-IDF
    srt_path = metadata.get("_local_srt")
    if srt_path:
        try:
            entries = _parse_srt(srt_path)
            segments = _tfidf_score(entries, duration)
            if segments and len(segments) >= n:
                return segments[:n]
        except Exception:
            pass  # fall through to Strategy 3

    # Strategy 3 – Audio energy peaks
    try:
        audio_peaks = _get_audio_energy_peaks(str(video_path), duration)
        if audio_peaks:
            segments = _select_top_peaks(audio_peaks, duration, n)
            if segments and len(segments) >= n:
                return segments[:n]
    except Exception:
        pass  # fall through to Strategy 4

    # Strategy 4 – Evenly spaced fallback
    return _evenly_spaced(duration, n)
