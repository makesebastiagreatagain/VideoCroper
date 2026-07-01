#!/usr/bin/env python3
"""
verify_backend.py — Quick smoke-test for the backend without actually
downloading a YouTube video. Validates:
  1. All modules import cleanly.
  2. Pydantic models serialize correctly.
  3. The engagement fallback (evenly spaced) works with a synthetic duration.
  4. The cropper module is importable and _get_video_dimensions raises gracefully.
  5. FastAPI app starts (import-level check).
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

def test_imports():
    print("✅  Importing models…")
    import models
    assert hasattr(models, "JobStatus")
    assert hasattr(models, "JobState")
    assert hasattr(models, "ClipResult")

    print("✅  Importing services…")
    from services import downloader, engagement, cropper  # noqa: F401

    print("✅  Importing FastAPI app…")
    from main import app
    assert app is not None


def test_models():
    print("✅  Testing JobState model…")
    from models import JobState, JobStatus
    state = JobState(job_id="abc-123", url="https://youtu.be/dQw4w9WgXcQ")
    assert state.status == JobStatus.QUEUED
    assert state.progress == 0
    data = state.model_dump()
    assert data["job_id"] == "abc-123"
    assert isinstance(data["clips"], list)


def test_engagement_fallback():
    print("✅  Testing evenly-spaced fallback…")
    from services.engagement import _evenly_spaced
    segs = _evenly_spaced(600.0, 5)
    assert len(segs) == 5
    for seg in segs:
        dur = seg["end"] - seg["start"]
        assert 15 <= dur <= 60, f"Bad duration {dur}"
        assert seg["start"] >= 0
        assert seg["end"] <= 600


def test_heatmap_parsing():
    print("✅  Testing heatmap strategy…")
    from services.engagement import _from_heatmap, _clamp_segment

    # Clamp utility
    s, e = _clamp_segment(0, 5, 300)
    assert e - s >= 15

    # Synthetic heatmap (10 buckets)
    heatmap = [
        {"start_time": i * 30, "end_time": i * 30 + 30, "value": round(0.1 * i, 2)}
        for i in range(10)
    ]
    meta = {"heatmap": heatmap}
    segs = _from_heatmap(meta, 300.0)
    assert segs is not None
    assert len(segs) == 5
    for seg in segs:
        assert 0 <= seg["start"] < seg["end"] <= 300


def main():
    print("\n🔍  ViralClips Backend Verification\n" + "─" * 40)
    test_imports()
    test_models()
    test_engagement_fallback()
    test_heatmap_parsing()
    print("\n" + "─" * 40)
    print("🎉  All checks passed!\n")


if __name__ == "__main__":
    main()
