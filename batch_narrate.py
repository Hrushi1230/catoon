"""Batch narration workaround for the Gemini free-tier TTS limit (10 req/day).

Instead of 164 separate TTS calls, we group the script into a few big chunks
(default 8 -> 8 calls), synthesize each as ONE audio file, then use Whisper
word-timestamps to align the KNOWN segment text back onto the audio and slice
it into the 164 per-segment WAVs that cpipe expects (audio/Sxx.wav + timing.json).

Two stages, run separately:

    python batch_narrate.py tts   [slug]   # Stage A: makes build/chunks/chunk_NN.wav  (USES API)
    python batch_narrate.py align [slug]   # Stage B: slices -> audio/Sxx.wav          (NO API, re-runnable)

slug defaults to "sleep" if omitted.
Stage A saves the chunk audio, so Stage B can be re-run/tuned for free.
"""

from __future__ import annotations

import difflib
import json
import math
import re
import sys
import time
import wave
from pathlib import Path

from cpipe import config, gemini, paths, script_parser

SLUG = "sleep"
N_CHUNKS = 8
MODEL = "gemini-3.1-flash-tts-preview"   # fresh free-tier quota (2.5 already spent today)
WHISPER_SIZE = "base"
PAUSE_BETWEEN_CALLS = 25.0               # seconds; keeps us under 3 req/min


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _project():
    pp = paths.ProjectPaths.for_slug(SLUG)
    cfg = config.load_config(pp.project_yaml)
    segments = script_parser.load_segments(pp.script_md)
    return pp, cfg, segments


def _chunk(seq, n):
    """Split seq into n contiguous groups of near-equal size."""
    k = math.ceil(len(seq) / n)
    return [seq[i : i + k] for i in range(0, len(seq), k)]


def _norm(word: str) -> str:
    """Lowercase, strip everything but letters/digits (for alignment matching)."""
    return re.sub(r"[^a-z0-9]", "", word.lower())


def _chunks_dir(pp):
    d = pp.build / "chunks"
    d.mkdir(parents=True, exist_ok=True)
    return d


# --------------------------------------------------------------------------- #
# Stage A — synthesize the chunks (API)
# --------------------------------------------------------------------------- #
def stage_tts():
    pp, cfg, segments = _project()
    groups = _chunk(segments, N_CHUNKS)
    cdir = _chunks_dir(pp)
    print(f"Synthesizing {len(groups)} chunks with {MODEL} (voice={cfg.voice})")

    for ci, group in enumerate(groups):
        out = cdir / f"chunk_{ci:02d}.wav"
        ids = f"{group[0].id}..{group[-1].id}"
        if out.exists():
            print(f"  [{ci:02d}] {ids}  skip (exists)")
            continue
        text = " ".join(" ".join(s.text.split()) for s in group)
        prompt = f"{gemini.DEFAULT_STYLE}: {text}"
        words = len(text.split())
        print(f"  [{ci:02d}] {ids}  {words} words -> calling API...")
        pcm = gemini.generate_pcm(prompt, voice=cfg.voice, model=MODEL)
        gemini.pcm_to_wav(pcm, out)
        print(f"       saved {out.name}")
        if ci != len(groups) - 1:
            time.sleep(PAUSE_BETWEEN_CALLS)
    print("Stage A done. Chunk audio in", cdir)


# --------------------------------------------------------------------------- #
# Stage B — align + slice (no API)
# --------------------------------------------------------------------------- #
def _whisper_words(wav_path):
    from faster_whisper import WhisperModel

    model = WhisperModel(WHISPER_SIZE, device="cpu", compute_type="int8")
    segs, _info = model.transcribe(str(wav_path), word_timestamps=True)
    words = []
    for s in segs:
        for w in (s.words or []):
            words.append((_norm(w.word), float(w.start), float(w.end)))
    return [w for w in words if w[0]]  # drop empties


def _map_known_to_whisper(known, whisp):
    """Return list mapping each known-word index -> whisper-word index (best guess)."""
    sm = difflib.SequenceMatcher(a=known, b=whisp, autojunk=False)
    mapping = [None] * len(known)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for off in range(i2 - i1):
                mapping[i1 + off] = j1 + off
        elif tag == "replace":
            span_k, span_w = i2 - i1, j2 - j1
            for off in range(span_k):
                frac = off / max(span_k, 1)
                mapping[i1 + off] = min(j2 - 1, j1 + int(frac * span_w))
        elif tag == "delete":
            for off in range(i2 - i1):
                mapping[i1 + off] = min(j1, len(whisp) - 1)
        # insert: extra whisper words, nothing to map
    # forward-fill any gaps
    last = 0
    for i in range(len(mapping)):
        if mapping[i] is None:
            mapping[i] = last
        else:
            last = mapping[i]
    return mapping


def _slice_wav(src_wav, start_s, end_s, out_wav):
    with wave.open(str(src_wav), "rb") as w:
        rate = w.getframerate()
        nframes = w.getnframes()
        sw, ch = w.getsampwidth(), w.getnchannels()
        a = max(0, int(start_s * rate))
        b = min(nframes, int(end_s * rate))
        w.setpos(a)
        frames = w.readframes(max(0, b - a))
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as o:
        o.setnchannels(ch)
        o.setsampwidth(sw)
        o.setframerate(rate)
        o.writeframes(frames)


def stage_align():
    pp, cfg, segments = _project()
    groups = _chunk(segments, N_CHUNKS)
    cdir = _chunks_dir(pp)
    pp.audio.mkdir(parents=True, exist_ok=True)
    timing = {}

    for ci, group in enumerate(groups):
        chunk_wav = cdir / f"chunk_{ci:02d}.wav"
        if not chunk_wav.exists():
            print(f"  [{ci:02d}] missing {chunk_wav.name} — run `tts` first; skipping")
            continue
        with wave.open(str(chunk_wav), "rb") as w:
            chunk_dur = w.getnframes() / w.getframerate()

        print(f"  [{ci:02d}] {group[0].id}..{group[-1].id}  whisper...")
        whisp = _whisper_words(chunk_wav)
        whisp_norm = [w[0] for w in whisp]

        # known words + the cumulative index of each segment's LAST word
        known, seg_last_idx = [], []
        for s in group:
            toks = [_norm(t) for t in s.text.split()]
            toks = [t for t in toks if t]
            known.extend(toks)
            seg_last_idx.append(len(known) - 1)

        mapping = _map_known_to_whisper(known, whisp_norm)

        # boundary end-time after each segment's last word
        bounds = []
        for li in seg_last_idx:
            wi = mapping[li] if 0 <= li < len(mapping) else len(whisp) - 1
            wi = min(max(wi, 0), len(whisp) - 1)
            bounds.append(whisp[wi][2])  # whisper word END time
        bounds[-1] = chunk_dur  # last segment runs to end of chunk
        # enforce monotonic, clamped
        for i in range(1, len(bounds)):
            bounds[i] = max(bounds[i], bounds[i - 1] + 0.05)
        bounds = [min(b, chunk_dur) for b in bounds]

        start = 0.0
        for s, end in zip(group, bounds):
            out = pp.audio_wav(s.id)
            _slice_wav(chunk_wav, start, end, out)
            timing[s.id] = round(end - start, 3)
            start = end

    pp.timing_json.parent.mkdir(parents=True, exist_ok=True)
    pp.timing_json.write_text(json.dumps(timing, indent=2), encoding="utf-8")
    total = sum(timing.values())
    print(f"Stage B done. {len(timing)} segment WAVs, total {total:.1f}s ({total/60:.1f} min)")
    print("timing:", pp.timing_json)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if len(sys.argv) > 2:
        SLUG = sys.argv[2]  # rebinds module global; _project() reads it
    if cmd == "tts":
        stage_tts()
    elif cmd == "align":
        stage_align()
    else:
        print(__doc__)
        sys.exit(1)
