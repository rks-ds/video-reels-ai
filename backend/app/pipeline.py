"""Pipeline orchestration: download → transcribe → analyze → clip.

Runs on a background thread; progress is reported through the JobStore so the
HTTP layer can poll status.
"""
from __future__ import annotations

import traceback

from . import clipper, config, downloader, highlights, transcriber
from .jobs import Clip, store


def run_job(job_id: str) -> None:
    job = store.get(job_id)
    if job is None:
        return
    try:
        _run(job_id, job.url)
    except downloader.DownloadError as exc:
        store.update(job_id, stage="error", error=str(exc))
    except clipper.ClipError as exc:
        store.update(job_id, stage="error", error=str(exc))
    except Exception as exc:  # noqa: BLE001 - surface anything else cleanly
        traceback.print_exc()
        store.update(job_id, stage="error", error=f"Unexpected error: {exc}")


def _run(job_id: str, url: str) -> None:
    # 1. Download ------------------------------------------------------------
    store.update(job_id, stage="downloading", progress=0.05)
    dl_dir = config.DOWNLOADS_DIR / job_id
    source, title, duration = downloader.download(url, dl_dir)
    store.update(job_id, title=title, progress=0.25)

    # 2. Transcribe ----------------------------------------------------------
    store.update(job_id, stage="transcribing", progress=0.3)
    segments = transcriber.transcribe(source)
    store.update(job_id, progress=0.6)

    # 3. Analyze -------------------------------------------------------------
    store.update(job_id, stage="analyzing", progress=0.65)
    windows = highlights.select_highlights(segments, duration)
    if not windows:
        store.update(job_id, stage="error", error="No clips could be generated from this video.")
        return

    # 4. Clip ----------------------------------------------------------------
    store.update(job_id, stage="clipping", progress=0.7)
    clips_dir = config.CLIPS_DIR / job_id
    clips: list[Clip] = []
    total = len(windows)
    for idx, (start, end) in enumerate(windows, start=1):
        filename = f"clip_{idx:02d}.mp4"
        out_path = clips_dir / filename
        clipper.cut_clip(source, start, end, out_path)
        clips.append(Clip(id=f"{job_id}-{idx}", start=start, end=end, filename=filename))
        store.update(job_id, clips=list(clips), progress=0.7 + 0.3 * (idx / total))

    store.update(job_id, stage="done", progress=1.0, clips=clips)
