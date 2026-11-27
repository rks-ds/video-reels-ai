"""In-memory job store and status models.

Single-user local app: a plain dict guarded by a lock is plenty. Jobs do not
survive a server restart, which is fine for this use case.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Literal

Stage = Literal[
    "queued",
    "downloading",
    "transcribing",
    "analyzing",
    "clipping",
    "done",
    "error",
]


@dataclass
class Clip:
    id: str
    start: float
    end: float
    filename: str


@dataclass
class Job:
    id: str
    url: str
    stage: Stage = "queued"
    progress: float = 0.0  # 0..1, best-effort
    error: str | None = None
    title: str | None = None
    clips: list[Clip] = field(default_factory=list)


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def create(self, url: str) -> Job:
        job = Job(id=uuid.uuid4().hex, url=url)
        with self._lock:
            self._jobs[job.id] = job
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def update(self, job_id: str, **fields) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            for key, value in fields.items():
                setattr(job, key, value)


store = JobStore()
