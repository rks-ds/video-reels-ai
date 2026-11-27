"""Heuristic highlight selection (no LLM).

Given a transcript and the video duration, pick up to ``MAX_CLIPS`` non-
overlapping ~30s windows that look the most "reel-worthy", using cheap
transcript-only signals: speech density plus a small bonus for hook cues
(questions, numbers, superlatives). Window boundaries are snapped to transcript
segment boundaries so clips don't start/end mid-sentence.
"""
from __future__ import annotations

import re

from . import config
from .transcriber import Segment

_HOOK_WORDS = {
    "best", "worst", "most", "never", "always", "secret", "surprising",
    "biggest", "first", "only", "amazing", "incredible", "insane", "crazy",
    "important", "mistake", "wrong", "right", "should", "must", "why", "how",
}
_WORD_RE = re.compile(r"\b\w+\b")
_BOUNDARY_TOLERANCE = 4.0  # snap clip end to a segment boundary within this many seconds


def _words(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def _window_score(segments: list[Segment], start: float, end: float) -> float:
    """Score a [start, end] window by speech density + hook-cue bonus."""
    word_count = 0
    hook_bonus = 0.0
    for seg in segments:
        mid = (seg.start + seg.end) / 2
        if start <= mid < end:
            words = _words(seg.text)
            word_count += len(words)
            if "?" in seg.text:
                hook_bonus += 1.0
            if any(ch.isdigit() for ch in seg.text):
                hook_bonus += 0.5
            hook_bonus += 0.5 * sum(1 for w in words if w in _HOOK_WORDS)
    span = max(end - start, 1.0)
    density = word_count / span  # words per second
    return density + 0.3 * hook_bonus


def _snap_end(segments: list[Segment], target_end: float, duration: float) -> float:
    """Snap the clip end to the nearest segment boundary near ``target_end``."""
    best = target_end
    best_dist = _BOUNDARY_TOLERANCE
    for seg in segments:
        for boundary in (seg.start, seg.end):
            dist = abs(boundary - target_end)
            if dist < best_dist:
                best, best_dist = boundary, dist
    return min(best, duration)


def select_highlights(
    segments: list[Segment], duration: float
) -> list[tuple[float, float]]:
    """Return a list of (start, end) windows, chronologically ordered."""
    if duration <= 0:
        return []

    # Short video: just one clip from the start.
    if duration <= config.CLIP_LEN:
        return [(0.0, duration)]

    if not segments:
        return _evenly_spaced(duration)

    # Build one candidate window anchored at each segment start.
    candidates: list[tuple[float, float, float]] = []  # (score, start, end)
    for seg in segments:
        start = max(0.0, min(seg.start, duration - config.CLIP_LEN))
        target_end = start + config.CLIP_LEN
        end = _snap_end(segments, target_end, duration)
        if end - start < config.CLIP_LEN * 0.6:  # too short after snapping
            end = min(start + config.CLIP_LEN, duration)
        score = _window_score(segments, start, end)
        candidates.append((score, start, end))

    if not candidates:
        return _evenly_spaced(duration)

    # Greedy, non-overlapping selection respecting a minimum gap between starts.
    candidates.sort(key=lambda c: c[0], reverse=True)
    selected: list[tuple[float, float]] = []
    for _score, start, end in candidates:
        if len(selected) >= config.MAX_CLIPS:
            break
        overlaps = any(
            start < s_end and end > s_start for s_start, s_end in selected
        )
        too_close = any(
            abs(start - s_start) < config.MIN_GAP for s_start, s_end in selected
        )
        if not overlaps and not too_close:
            selected.append((start, end))

    selected.sort(key=lambda w: w[0])
    return selected


def _evenly_spaced(duration: float) -> list[tuple[float, float]]:
    """Fallback when there's no usable speech: spread clips across the video."""
    n = min(config.MAX_CLIPS, max(1, int(duration // config.CLIP_LEN)))
    if n == 1:
        start = max(0.0, (duration - config.CLIP_LEN) / 2)
        return [(start, min(start + config.CLIP_LEN, duration))]
    step = (duration - config.CLIP_LEN) / (n - 1)
    windows = []
    for i in range(n):
        start = i * step
        windows.append((start, min(start + config.CLIP_LEN, duration)))
    return windows
