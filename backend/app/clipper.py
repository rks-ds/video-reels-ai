"""Cut and reframe clips with ffmpeg (invoked as a system binary)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from . import config


class ClipError(Exception):
    pass


# Center-crop to 9:16, then scale to the output frame. setsar=1 normalizes the
# sample aspect ratio so players don't stretch the result.
_VF = (
    "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',"
    f"scale={config.OUT_WIDTH}:{config.OUT_HEIGHT},setsar=1"
)


def _ffmpeg_bin() -> str:
    path = shutil.which("ffmpeg")
    if not path:
        raise ClipError("ffmpeg not found on PATH. Install it (e.g. `brew install ffmpeg`).")
    return path


def cut_clip(source: Path, start: float, end: float, out_path: Path) -> None:
    """Produce a single vertical clip covering [start, end]."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    duration = max(end - start, 0.1)
    cmd = [
        _ffmpeg_bin(),
        "-y",
        "-ss", f"{start:.3f}",
        "-i", str(source),
        "-t", f"{duration:.3f}",
        "-vf", _VF,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not out_path.exists():
        tail = (proc.stderr or "").strip().splitlines()[-5:]
        raise ClipError("ffmpeg failed:\n" + "\n".join(tail))
