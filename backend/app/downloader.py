"""Download a YouTube video to a local mp4 using yt-dlp's Python API."""
from __future__ import annotations

from pathlib import Path

from yt_dlp import YoutubeDL

from . import config


class DownloadError(Exception):
    pass


def download(url: str, dest_dir: Path) -> tuple[Path, str, float]:
    """Download ``url`` into ``dest_dir``.

    Returns (video_path, title, duration_seconds).
    Raises DownloadError on failure or if the video is too long.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    outtmpl = str(dest_dir / "source.%(ext)s")

    ydl_opts = {
        "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
        "merge_output_format": "mp4",
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            duration = float(info.get("duration") or 0)
            if duration and duration > config.MAX_SOURCE_SECONDS:
                raise DownloadError(
                    f"Video is {duration / 60:.1f} min long; max is "
                    f"{config.MAX_SOURCE_SECONDS / 60:.0f} min."
                )
            title = info.get("title") or "video"
            ydl.download([url])
    except DownloadError:
        raise
    except Exception as exc:  # yt-dlp raises a variety of error types
        raise DownloadError(f"Could not download video: {exc}") from exc

    # yt-dlp merges to mp4; find the produced file.
    candidates = sorted(dest_dir.glob("source.*"))
    video = next((p for p in candidates if p.suffix == ".mp4"), None)
    if video is None:
        video = candidates[0] if candidates else None
    if video is None or not video.exists():
        raise DownloadError("Download finished but no output file was found.")

    return video, title, duration
