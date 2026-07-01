from __future__ import annotations

import uuid
import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from models import JobStatus, JobState, ClipResult
from services.downloader import download_video
from services.engagement import find_top_segments
from services.cropper import crop_to_vertical

# ────────────────────────────── constants ──────────────────────────────
OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

# In-memory job store: job_id → JobState
JOBS: dict[str, JobState] = {}


# ─────────────────────────────── lifespan ──────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Clean up stale temp files on shutdown (optional)


# ──────────────────────────────── app ──────────────────────────────────
app = FastAPI(
    title="Viral Clips API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")


# ─────────────────────────────── models ────────────────────────────────
class StartRequest(BaseModel):
    url: str


# ─────────────────────────────── helpers ───────────────────────────────
def update_job(job_id: str, **kwargs):
    state = JOBS.get(job_id)
    if state:
        for k, v in kwargs.items():
            setattr(state, k, v)


async def process_video(job_id: str, url: str):
    """Main background pipeline."""
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    try:
        # ── Step 1: Download ──────────────────────────────────────────
        update_job(job_id, status=JobStatus.DOWNLOADING, step="Downloading video…", progress=5)
        video_path, metadata = await asyncio.to_thread(download_video, url, job_dir)

        # ── Step 2: Detect segments ───────────────────────────────────
        update_job(job_id, status=JobStatus.ANALYZING, step="Analyzing engagement data…", progress=30)
        segments = await asyncio.to_thread(find_top_segments, video_path, metadata, n=5)

        # ── Step 3: Crop each segment ─────────────────────────────────
        clips: list[ClipResult] = []
        for i, seg in enumerate(segments):
            pct = 40 + i * 12
            update_job(
                job_id,
                status=JobStatus.CROPPING,
                step=f"Cropping clip {i + 1} of 5… ({seg['start']:.0f}s – {seg['end']:.0f}s)",
                progress=pct,
            )
            out_path = job_dir / f"clip_{i + 1}.mp4"
            await asyncio.to_thread(
                crop_to_vertical,
                str(video_path),
                float(seg["start"]),
                float(seg["end"]),
                str(out_path),
            )
            clips.append(
                ClipResult(
                    index=i + 1,
                    start=seg["start"],
                    end=seg["end"],
                    duration=round(seg["end"] - seg["start"], 2),
                    filename=f"clip_{i + 1}.mp4",
                    url=f"/outputs/{job_id}/clip_{i + 1}.mp4",
                    score=seg.get("score", 0.0),
                    reason=seg.get("reason", ""),
                )
            )

        update_job(job_id, status=JobStatus.DONE, step="Done! Your clips are ready.", progress=100, clips=clips)

    except Exception as exc:
        import traceback
        update_job(
            job_id,
            status=JobStatus.ERROR,
            step=f"Error: {exc}",
            progress=0,
            error=traceback.format_exc(),
        )


# ──────────────────────────────── routes ───────────────────────────────
@app.post("/api/clips/start")
async def start_job(body: StartRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    JOBS[job_id] = JobState(job_id=job_id, url=body.url)
    background_tasks.add_task(process_video, job_id, body.url)
    return {"job_id": job_id}


@app.get("/api/clips/{job_id}")
async def get_job(job_id: str):
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(status_code=404, detail="Job not found")
    return state


@app.get("/api/clips/{job_id}/stream")
async def stream_job(job_id: str):
    """SSE endpoint that pushes job status updates."""
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator():
        import json
        last_data = None
        while True:
            state = JOBS.get(job_id)
            if state is None:
                break
            data = state.model_dump()
            if data != last_data:
                last_data = data
                yield f"data: {json.dumps(data)}\n\n"
            if state.status in (JobStatus.DONE, JobStatus.ERROR):
                break
            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
