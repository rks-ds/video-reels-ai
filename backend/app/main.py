"""FastAPI app: submit jobs, poll status, download clips."""
from __future__ import annotations

import threading

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config, pipeline
from .jobs import Job, store

app = FastAPI(title="Video Cutter AI")

# Local dev: the Vite dev server also proxies /api, but allow direct calls too.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateJobRequest(BaseModel):
    url: str


class CreateJobResponse(BaseModel):
    job_id: str


def _serialize(job: Job) -> dict:
    return {
        "job_id": job.id,
        "status": job.stage,
        "stage": job.stage,
        "progress": job.progress,
        "error": job.error,
        "title": job.title,
        "clips": [
            {
                "id": c.id,
                "start": round(c.start, 2),
                "end": round(c.end, 2),
                "filename": c.filename,
                "download_url": f"/api/clips/{job.id}/{c.filename}",
            }
            for c in job.clips
        ],
    }


@app.post("/api/jobs", response_model=CreateJobResponse)
def create_job(req: CreateJobRequest) -> CreateJobResponse:
    url = req.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="A YouTube URL is required.")
    job = store.create(url)
    threading.Thread(target=pipeline.run_job, args=(job.id,), daemon=True).start()
    return CreateJobResponse(job_id=job.id)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return _serialize(job)


@app.get("/api/clips/{job_id}/{filename}")
def get_clip(job_id: str, filename: str) -> FileResponse:
    # Guard against path traversal: only allow plain clip filenames.
    if "/" in filename or ".." in filename or not filename.endswith(".mp4"):
        raise HTTPException(status_code=400, detail="Invalid filename.")
    path = (config.CLIPS_DIR / job_id / filename).resolve()
    if not str(path).startswith(str(config.CLIPS_DIR.resolve())) or not path.exists():
        raise HTTPException(status_code=404, detail="Clip not found.")
    # FileResponse sets `Content-Disposition: attachment` from `filename`.
    return FileResponse(path, media_type="video/mp4", filename=filename)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}
