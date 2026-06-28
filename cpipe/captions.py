"""Caption generation — produce an SRT to burn into the final video (T7).

Three engines (config ``caption_engine``):
- ``segment`` — one cue per script segment, timed from the per-segment audio durations
  (``build/timing.json``). Deterministic, no dependencies, no network. The default-safe
  fallback.
- ``whisper`` — transcribe the concatenated narration with faster-whisper for
  phrase-level timing. Lazy-imported so the package works without it installed.
- ``none``    — no captions.

Pure helpers (timestamp/SRT formatting, segment cues) are unit-tested; the whisper
path is integration-only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_WHISPER_MODEL = "base"


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


def format_timestamp(seconds: float) -> str:
    """Format seconds as an SRT timestamp ``HH:MM:SS,mmm``."""
    ms_total = int(round(max(0.0, seconds) * 1000))
    hours, ms_total = divmod(ms_total, 3_600_000)
    minutes, ms_total = divmod(ms_total, 60_000)
    secs, ms = divmod(ms_total, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def to_srt(cues: list[Cue]) -> str:
    """Render cues as SRT text."""
    blocks = [
        f"{i}\n{format_timestamp(c.start)} --> {format_timestamp(c.end)}\n{c.text}\n"
        for i, c in enumerate(cues, start=1)
    ]
    return "\n".join(blocks)


def write_srt(cues: list[Cue], path: Path | str) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_srt(cues), encoding="utf-8")
    return path


def segment_cues(segments: list, timing: dict[str, float]) -> list[Cue]:
    """One cue per segment, timed by the cumulative per-segment narration durations."""
    cues: list[Cue] = []
    clock = 0.0
    for seg in segments:
        dur = timing.get(seg.id)
        if dur is None:
            continue
        text = " ".join(seg.text.split())
        cues.append(Cue(clock, clock + dur, text))
        clock += dur
    return cues


def whisper_cues(audio_path: Path | str, *, model_size: str = DEFAULT_WHISPER_MODEL) -> list[Cue]:
    """Transcribe *audio_path* with faster-whisper (lazy import). Integration path."""
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(str(audio_path))
    return [Cue(s.start, s.end, s.text.strip()) for s in segments]


def generate(
    engine: str,
    *,
    segments: list,
    timing: dict[str, float],
    audio_path: Path | str,
    out_srt: Path | str,
    model_size: str = DEFAULT_WHISPER_MODEL,
) -> Path | None:
    """Dispatch on *engine*; write the SRT and return its path (or None for 'none')."""
    if engine == "none":
        return None
    if engine == "whisper":
        cues = whisper_cues(audio_path, model_size=model_size)
    elif engine == "segment":
        cues = segment_cues(segments, timing)
    else:
        raise ValueError(f"unknown caption engine {engine!r}")
    return write_srt(cues, out_srt)
