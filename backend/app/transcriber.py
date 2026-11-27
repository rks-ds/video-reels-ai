"""Transcribe audio with faster-whisper.

The model is loaded lazily and cached process-wide so repeated jobs don't pay
the load cost each time. The first ever run downloads the model weights.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from faster_whisper import WhisperModel

from . import config

_model: WhisperModel | None = None


@dataclass
class Segment:
    start: float
    end: float
    text: str


def _get_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(
            config.WHISPER_MODEL,
            device=config.WHISPER_DEVICE,
            compute_type=config.WHISPER_COMPUTE_TYPE,
        )
    return _model


def transcribe(media_path: Path) -> list[Segment]:
    """Return ordered transcript segments. Empty list if no speech detected."""
    model = _get_model()
    segments, _info = model.transcribe(str(media_path), vad_filter=True)
    return [
        Segment(start=float(s.start), end=float(s.end), text=(s.text or "").strip())
        for s in segments
    ]
