"""Application configuration and shared paths."""
from __future__ import annotations

from pathlib import Path

# Base directories -----------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
STORAGE_DIR = BASE_DIR / "storage"
DOWNLOADS_DIR = STORAGE_DIR / "downloads"
CLIPS_DIR = STORAGE_DIR / "clips"

for _d in (DOWNLOADS_DIR, CLIPS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Clipping parameters --------------------------------------------------------
CLIP_LEN = 30.0          # seconds per reel clip
MAX_CLIPS = 5            # most clips to produce per video
MIN_GAP = 10.0           # minimum gap (s) between selected clip starts
MAX_SOURCE_SECONDS = 20 * 60  # reject videos longer than this (keeps local runs sane)

# Output frame (vertical 9:16 reel)
OUT_WIDTH = 1080
OUT_HEIGHT = 1920

# Transcription --------------------------------------------------------------
WHISPER_MODEL = "base"   # faster-whisper model size (tiny/base/small/medium)
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"  # good tradeoff on Apple Silicon CPU
