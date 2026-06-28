"""Karaoke-style ASS captions: one segment per line, current word highlighted in red.

Each line shows the full segment sentence. As narration plays, the current
spoken word turns RED while all other words stay WHITE.

Usage:
    python karaoke_captions.py [slug]        # build full karaoke video
    python karaoke_captions.py ass [slug]    # write .ass file only (inspect first)

slug defaults to "sleep" if omitted.
Output:  projects/<slug>/out/<slug>_karaoke.mp4
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from cpipe import config, paths, script_parser

SLUG = "sleep"
WHISPER_SIZE = "base"          # faster-whisper model size
FONT_NAME = "Arial"
FONT_SIZE = 56                 # larger and readable on 1920x1080
MARGIN_V = 80                  # pixels up from bottom
OUTLINE = 2.5                  # black border thickness (readability)
SHADOW = 0
MAX_LINE_CHARS = 58            # split longer sentences so each chunk fits one line at font 56
COLOR_NORMAL = "&HFFFFFF"      # white  (ASS BGR format)
COLOR_HIGHLIGHT = "&H0000FF"   # red    (ASS: B=00 G=00 R=FF → red)
COLOR_OUTLINE = "&H000000"     # black border
COLOR_BACK = "&H80000000"      # semi-transparent shadow


# --------------------------------------------------------------------------- #
# ASS helpers
# --------------------------------------------------------------------------- #
ASS_HEADER = """\
[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.601

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},{normal},&HFFFFFF,{outline},{back},-1,0,0,0,100,100,0.5,0,1,{ol_w},{sh},2,30,30,{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ass_time(sec: float) -> str:
    """Convert seconds to ASS timestamp H:MM:SS.cc (centiseconds)."""
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    cs = round((s % 1) * 100)
    s = int(s)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _ass_line(start: float, end: float, text: str) -> str:
    return f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Default,,0,0,0,,{text}\n"


def _split_into_lines(words: list[str]) -> list[list[str]]:
    """Split word list into chunks where each chunk fits on one line (<= MAX_LINE_CHARS chars)."""
    if not words:
        return []
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if cur and len(test) > MAX_LINE_CHARS:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def _karaoke_text(words: list[str], highlight_idx: int) -> str:
    """Return ASS line with word at highlight_idx in red, rest white."""
    parts = []
    for i, w in enumerate(words):
        if i == highlight_idx:
            parts.append(f"{{\\c{COLOR_HIGHLIGHT}&}}{w}{{\\c{COLOR_NORMAL}&}}")
        else:
            parts.append(w)
    return " ".join(parts)


# --------------------------------------------------------------------------- #
# Whisper word-level transcription
# --------------------------------------------------------------------------- #
def _whisper_words(wav_path: Path) -> list[tuple[str, float, float]]:
    """Return list of (word, start_s, end_s) for the given WAV."""
    from faster_whisper import WhisperModel

    model = WhisperModel(WHISPER_SIZE, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(wav_path), word_timestamps=True)
    out = []
    for s in segs:
        for w in (s.words or []):
            word = w.word.strip()
            if word:
                out.append((word, float(w.start), float(w.end)))
    return out


# --------------------------------------------------------------------------- #
# Build ASS events for one segment
# --------------------------------------------------------------------------- #
def _segment_events(
    seg_text: str,
    seg_start: float,      # absolute start in final video (seconds)
    seg_end: float,        # absolute end in final video (seconds)
    wav_path: Path,
) -> list[str]:
    """
    Transcribe seg WAV with Whisper, align against known text, build ASS events.
    Returns a list of ASS Dialogue lines.
    """
    display_words = seg_text.split()
    if not display_words:
        return []

    # Split into one-line chunks so nothing wraps
    line_chunks = _split_into_lines(display_words)

    # Whisper word timestamps (relative to segment WAV start = 0)
    try:
        whisper_words = _whisper_words(wav_path)
    except Exception:
        whisper_words = []

    n_d = len(display_words)
    n_w = len(whisper_words)

    def abs_word_time(di: int) -> tuple[float, float]:
        """Absolute (start, end) for display word index di using whisper or even spacing."""
        if n_w == 0:
            dur = seg_end - seg_start
            step = dur / n_d
            return seg_start + di * step, seg_start + (di + 1) * step
        wi_s = min(int(di * n_w / n_d), n_w - 1)
        wi_e = min(max(int((di + 1) * n_w / n_d), wi_s + 1), n_w) - 1
        s = max(seg_start, seg_start + whisper_words[wi_s][1])
        e = max(s + 0.05, min(seg_end, seg_start + whisper_words[wi_e][2]))
        return s, e

    events = []
    global_di = 0  # index into display_words across all chunks
    for chunk in line_chunks:
        chunk_size = len(chunk)
        for local_i, _ in enumerate(chunk):
            di = global_di + local_i
            ws, we = abs_word_time(di)
            # Show only THIS chunk's words; highlight the current word
            events.append(_ass_line(ws, we, _karaoke_text(chunk, local_i)))
        global_di += chunk_size

    return events


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def build_ass(pp, cfg, segments, timing) -> Path:
    ass_path = pp.build / "captions_karaoke.ass"

    header = ASS_HEADER.format(
        font=FONT_NAME,
        size=FONT_SIZE,
        normal=COLOR_NORMAL,
        outline=COLOR_OUTLINE,
        back=COLOR_BACK,
        ol_w=OUTLINE,
        sh=SHADOW,
        margin=MARGIN_V,
    )

    lines = [header]
    clock = 0.0

    for seg in segments:
        dur = timing.get(seg.id)
        if dur is None:
            continue
        seg_start = clock
        seg_end = clock + dur
        wav = pp.audio_wav(seg.id)

        if not wav.exists():
            clock = seg_end
            continue

        print(f"  whisper {seg.id} ({seg.word_count}w)...", end=" ", flush=True)
        evs = _segment_events(seg.text, seg_start, seg_end, wav)
        lines.extend(evs)
        print(f"{len(evs)} events")
        clock = seg_end

    ass_path.write_text("".join(lines), encoding="utf-8")
    print(f"\nASS written: {ass_path}  ({len(lines)-1} events)")
    return ass_path


def render_video(pp, ass_path: Path) -> Path:
    src = pp.out / f"{SLUG}.mp4"
    out = pp.out / f"{SLUG}_karaoke.mp4"
    if not src.exists():
        raise SystemExit(f"source video not found: {src}  (run assemble first)")

    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y",
        "-i", str(src),
        "-vf", f"ass={ass_escaped}",
        "-c:a", "copy",
        "-preset", "fast",
        str(out),
    ]
    print("\nRendering karaoke video (this may take a few minutes)...")
    subprocess.run(cmd, check=True)
    size_mb = out.stat().st_size / 1_048_576
    print(f"\nDone: {out}  ({size_mb:.0f} MB)")
    return out


if __name__ == "__main__":
    argv = sys.argv[1:]
    ass_only = "ass" in argv
    slug_args = [a for a in argv if a != "ass"]
    if slug_args:
        SLUG = slug_args[0]  # rebinds module global; render_video reads it

    pp = paths.ProjectPaths.for_slug(SLUG)
    cfg = config.load_config(pp.project_yaml)
    segments = script_parser.load_segments(pp.script_md)
    timing = json.loads(pp.timing_json.read_text(encoding="utf-8"))

    ass = build_ass(pp, cfg, segments, timing)
    if not ass_only:
        render_video(pp, ass)
