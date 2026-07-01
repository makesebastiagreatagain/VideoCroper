from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel


class JobStatus(str, Enum):
    QUEUED = "queued"
    DOWNLOADING = "downloading"
    ANALYZING = "analyzing"
    CROPPING = "cropping"
    DONE = "done"
    ERROR = "error"


class ClipResult(BaseModel):
    index: int
    start: float
    end: float
    duration: float
    filename: str
    url: str
    score: float
    reason: str


class JobState(BaseModel):
    job_id: str
    url: str
    status: JobStatus = JobStatus.QUEUED
    step: str = "Queued…"
    progress: int = 0
    clips: list[ClipResult] = []
    error: Optional[str] = None
