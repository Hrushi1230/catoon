# Spec: Cartoon-History Video Pipeline (`cpipe`)

> Status: **DRAFT — awaiting approval.** This is Phase 1 (Specify) of spec-driven development. Do not implement until approved.
>
> Companion docs: [CHANNEL-ANALYSIS-and-PIPELINE.md](CHANNEL-ANALYSIS-and-PIPELINE.md) · [CONSISTENCY-and-PRODUCTION-PIPELINE.md](CONSISTENCY-and-PRODUCTION-PIPELINE.md) · [TOOLING-DECISION-Remotion-vs-HyperFrames-vs-MoneyPrinter.md](TOOLING-DECISION-Remotion-vs-HyperFrames-vs-MoneyPrinter.md)

---

## Objective

Build **`cpipe`** — a Python CLI that automates the non-creative stages of producing a faceless "ancient humans" cartoon-history explainer, while keeping a **manual quality gate on the creative core** (character images, hero clips).

**Who it's for:** the channel operator (you) — comfortable with code/CLI, on **Windows**, holding **5 Gemini Pro app accounts + 10 Google accounts**, plus a **free Google AI Studio API key** for automation.

**The division of labor (this is the whole philosophy):**

| Stage | Who | How |
|---|---|---|
| Script draft | `cpipe` (LLM) → **you edit** | Gemini API drafts segmented `script.md`; you rewrite for voice |
| Character/scene images | **YOU (manual)** | Nano Banana Pro in the Gemini app → drop into `scenes/<id>.png` |
| Voiceover | `cpipe` (auto) | **Per-segment** TTS via Gemini API → `audio/<id>.wav` |
| Hero motion clips | **YOU (manual)** | Veo in Gemini app → drop into `heroes/<id>.mp4` (optional) |
| Ken Burns motion | `cpipe` (auto) | FFmpeg `zoompan`, each clip length = its segment's audio length |
| Captions | `cpipe` (auto) | faster-whisper → burned SRT (fallback: segment-level) |
| Assemble | `cpipe` (auto) | FFmpeg concat video + narration + ducked music → final MP4 |
| Thumbnail / publish | **YOU (manual)** | Out of scope for Stage 1 |

**Success looks like:** given an edited `script.md` and a complete `scenes/` folder, **one command** (`python pipeline.py build --slug <name>`) produces a finished 16:9 MP4 where every image is on screen for exactly as long as its narration, with Ken Burns motion, burned captions, and a music bed — for **$0 marginal cost**.

**Why this scope:** the consistency problem is solved upstream in Gemini (manual); `cpipe` removes the tedious, deterministic 80% (TTS, motion, captions, muxing). Keeping images/hero clips manual is also the **monetization moat** — YouTube demonetizes fully-automated "AI slop," so the human editorial layer is a feature.

---

## Tech Stack

| Concern | Choice | Notes |
|---|---|---|
| Language | **Python 3.11+** | Windows-first; pathlib everywhere |
| CLI | **argparse** (stdlib) | Zero-dep, subcommand-based |
| Video engine | **FFmpeg + ffprobe** (external, on PATH) | The only heavy dependency; `doctor` verifies it |
| Google models | **`google-genai`** SDK | Both LLM script draft + per-segment TTS, one key |
| Captions | **`faster-whisper`** (optional) | Local, free; graceful fallback if absent |
| Config | **PyYAML** | `project.yaml` per project |
| Lint/format | **ruff** | `ruff format` + `ruff check` |
| Tests | **pytest** + **pytest-mock** | API mocked; ffmpeg cmd-builders unit-tested |
| Secrets | **`.env`** (python-dotenv) or env var | `GEMINI_API_KEY`; never committed |

**Explicitly deferred (documented, not built now):** Remotion Stage-2 renderer (animated captions/lower-thirds), Veo clip automation, YouTube auto-upload, multi-account API-key rotation.

---

## Commands

```bash
# Environment
python pipeline.py doctor                       # verify ffmpeg, ffprobe, deps, API key

# Per-project lifecycle (slug = project folder name)
python pipeline.py new     --slug boredom                          # scaffold projects/boredom/
python pipeline.py draft   --slug boredom --topic "how ancient humans killed boredom"
                                                                   # LLM → script.md + scenes/PROMPTS.md  (you then edit + generate images)
python pipeline.py status  --slug boredom                          # dashboard: which segments have text/image/audio/clip
python pipeline.py tts     --slug boredom                          # per-segment narration → audio/<id>.wav
python pipeline.py kenburns --slug boredom                         # → clips/<id>.mp4 (uses heroes/<id>.mp4 if present)
python pipeline.py captions --slug boredom                         # → build/captions.srt
python pipeline.py assemble --slug boredom                         # → out/boredom.mp4
python pipeline.py build   --slug boredom                          # tts → kenburns → captions → assemble (skips manual gates)

# Dev
ruff format . && ruff check .
pytest -q
pytest --cov=cpipe --cov-report=term-missing
```

**CLI rules:** every step is **idempotent** (re-running overwrites its own outputs cleanly) and **resumable** (skips work whose output is newer than its input unless `--force`). `build` **fails loudly** with a per-segment list if any `scenes/<id>.png` is missing.

---

## Project Structure

```
cartoon/
├── pipeline.py                 # thin launcher → cpipe.cli:main  (enables `python pipeline.py ...`)
├── cpipe/                      # the package (source)
│   ├── __init__.py
│   ├── cli.py                  # argparse, subcommand dispatch
│   ├── config.py               # ProjectConfig dataclass + project.yaml loader
│   ├── script_parser.py        # script.md → list[Segment]
│   ├── gemini.py               # google-genai: draft_script(), synthesize_segment()
│   ├── motion.py               # motion presets + zoom-increment math from duration
│   ├── kenburns.py             # build zoompan command; render clips; hero override
│   ├── captions.py             # faster-whisper → SRT (+ segment-level fallback)
│   ├── assemble.py             # concat lists, mux, music duck, burn captions
│   ├── ffmpeg.py               # run() wrapper (arg-list, logged), ffprobe_duration()
│   └── paths.py                # project path helpers
├── templates/
│   ├── project.yaml            # scaffolded by `new`
│   ├── script.md               # segment skeleton
│   └── PROMPTS.md              # per-segment image-prompt template (character-bible aware)
├── characters/                 # og_sheet.png, narrator_sheet.png  (manual, reusable)
├── projects/
│   └── <slug>/
│       ├── project.yaml        # title, voice, style_prompt, resolution, music...
│       ├── script.md           # SOURCE OF TRUTH (you edit)
│       ├── scenes/             # YOU drop S01.png …            (manual gate)
│       ├── heroes/             # YOU drop S05.mp4 … (optional)  (manual gate)
│       ├── assets/             # music.mp3, sfx
│       ├── audio/              # generated per-segment TTS
│       ├── clips/              # generated Ken Burns / hero clips
│       ├── build/              # timing.json, captions.srt, concat.txt (intermediates)
│       └── out/                # final <slug>.mp4
├── tests/
│   ├── fixtures/               # tiny pngs, short wav, sample script.md
│   ├── test_script_parser.py
│   ├── test_motion.py
│   ├── test_kenburns_cmd.py
│   ├── test_assemble_cmd.py
│   └── test_config.py
├── requirements.txt
├── README.md
└── SPEC.md
```

### Data model — convention over configuration

**`script.md` is the single editable source of truth.** Each `## Sxx` heading begins a segment; the prose beneath is its narration. Image and hero files are mapped **by filename convention** (`scenes/<id>.png`, `heroes/<id>.mp4`) — no manifest to hand-maintain.

```markdown
## S01 · hook
Before Netflix, before books, before fire was even reliable — what did humans
do when they were bored? The answer might be why you have an imagination at all.

## S02 · body {motion=pan_lr}
Boredom isn't a bug. It may have built civilization.

## S03 · body
Forty thousand years ago, someone carved a flute from a vulture's bone…
```

- **Segment id** (`S01`) → narration audio `audio/S01.wav` → image `scenes/S01.png` → clip `clips/S01.mp4`.
- **`· kind`** (hook/body/payoff/outro) is metadata for future styling; optional.
- **`{motion=...}`** inline tag overrides the default alternating zoom; optional.
- **Hero override:** if `heroes/S05.mp4` exists, it replaces the Ken Burns clip for S05 (trimmed/padded to that segment's audio length).
- **Per-segment durations** are measured from the generated wav via `ffprobe` and cached in `build/timing.json`.

`project.yaml`:
```yaml
title: "How Did Ancient Humans Kill Boredom?"
voice: Charon                 # Gemini TTS voice name
speaking_rate: 0.95
style_prompt: "western cartoon, cel-shaded, clean bold lineart, soft warm palette"
resolution: 1920x1080
fps: 30
default_motion: alternate     # zoom_in | zoom_out | pan_lr | pan_rl | alternate
max_zoom: 1.18
music: assets/music.mp3
music_gain_db: -22
caption_engine: whisper       # whisper | segment | none
```

---

## Code Style

PEP 8 + full type hints, `ruff`-formatted. **Pure functions build commands (return `list[str]`); a single wrapper runs them** — so ffmpeg logic is unit-testable without ever invoking ffmpeg. **No `shell=True`**, ever (Windows path safety). `pathlib.Path` for all paths.

```python
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Segment:
    id: str               # "S01"
    kind: str             # "hook" | "body" | "payoff" | "outro"
    text: str             # narration for this beat
    motion: str | None    # per-segment override, else project default

def kenburns_cmd(
    image: Path, out: Path, *, duration_s: float, fps: int,
    size: str, motion: str, max_zoom: float,
) -> list[str]:
    """Build an FFmpeg zoompan command. Pure: returns args, runs nothing."""
    frames = max(1, round(duration_s * fps))
    step = (max_zoom - 1.0) / frames                       # reach max_zoom exactly at clip end
    z = f"min(zoom+{step:.6f},{max_zoom})"
    x, y = _pan_expr(motion)                               # centered zoom or directional pan
    vf = (
        f"scale=8000:-1,"                                  # pre-scale: kills zoompan jitter
        f"zoompan=z='{z}':d={frames}:x='{x}':y='{y}':s={size}:fps={fps}"
    )
    return [
        "ffmpeg", "-y", "-i", str(image),
        "-vf", vf, "-t", f"{duration_s:.3f}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out),
    ]
```

Conventions: snake_case functions, PascalCase dataclasses, module-private helpers prefixed `_`. Docstrings state the contract (esp. "pure" vs "runs/IO"). Errors are explicit `raise` with actionable messages (e.g. `"Missing scenes/S03.png — generate it in Gemini, then re-run."`).

---

## Testing Strategy

- **Framework:** `pytest`; mocks via `pytest-mock`. Run: `pytest -q`; coverage: `pytest --cov=cpipe`.
- **Tests live in** `tests/`, fixtures in `tests/fixtures/`.
- **Network is never hit in tests** — `cpipe.gemini` is mocked. No real API calls, no quota spend in CI.
- **Levels:**
  - *Unit (the bulk):* `script.md` parser (segments, ids, inline tags, malformed input), motion math (zoom step reaches `max_zoom` at last frame; pan expressions), command builders (`kenburns_cmd`, assemble/concat/duck/burn arg lists asserted as strings), config loader (defaults + overrides + validation).
  - *Integration (smoke):* assemble a 2-segment video from fixture PNGs + a short silent WAV → assert an MP4 is produced with the expected duration (runs real ffmpeg on tiny inputs; skipped with a clear marker if ffmpeg absent).
- **Coverage target:** ≥80% on `script_parser`, `motion`, `kenburns`, `assemble`, `config` (the deterministic core). API/IO glue can be lighter.

---

## Boundaries

**Always:**
- Use `pathlib.Path` and arg-list `subprocess` (never `shell=True`).
- Type-hint public functions; keep command-builders pure and tested.
- Run `ruff format`, `ruff check`, and `pytest` before any commit.
- Keep `GEMINI_API_KEY` in `.env`/env var; add `.env`, `projects/`, `*.mp4`, `*.wav`, model caches to `.gitignore`.
- Make every step idempotent and resumable; `build` validates inputs and fails with a per-segment missing-asset list.

**Ask first:**
- Adding any new dependency beyond the stack above.
- Changing the `script.md` / `project.yaml` format or filename conventions.
- Changing default motion/zoom/caption-style values.
- Anything that spends paid API quota beyond free-tier TTS, or hits the network in tests.

**Never:**
- Commit secrets or `.env`.
- Delete or overwrite files in `scenes/`, `heroes/`, `assets/`, or `characters/` — that's the user's manual creative work.
- Auto-upload to YouTube or any external service without explicit per-action confirmation.
- Fabricate facts in drafted scripts — ground claims or flag them `[UNVERIFIED]` for the human editor.

---

## Success Criteria

1. `python pipeline.py doctor` reports OK for ffmpeg, ffprobe, Python deps, and a readable API key — or names exactly what's missing.
2. `new --slug X` scaffolds the full `projects/X/` tree from templates.
3. `draft --slug X --topic "..."` produces an **editable segmented `script.md`** plus `scenes/PROMPTS.md` (per-segment image prompts that reference the character bible/style).
4. `tts` generates one WAV per segment; durations cached to `build/timing.json`.
5. `kenburns` produces one clip per segment whose length equals its narration WAV (±1 frame), with motion reaching `max_zoom` exactly at the end; a present `heroes/<id>.mp4` correctly overrides that segment.
6. `assemble` outputs `out/<slug>.mp4` (16:9, configured fps) where **each image shows for exactly its narration duration**, captions are burned in, and the music bed is ducked under the voice.
7. `build` runs the chain end-to-end and **fails with a clear list** if any `scenes/<id>.png` is missing.
8. Re-running any step is idempotent; `--force` forces rebuild.
9. `ruff check` clean; `pytest` green; core modules ≥80% covered; no test touches the network.

---

## Open Questions

1. **Gemini TTS voice + model names** — exact current API identifiers (e.g. voice "Charon", model `gemini-2.5-flash-preview-tts`) to be confirmed against the live API at implementation time; `project.yaml` keeps them configurable.
2. **Caption visual style** — default font/size/position/outline. Propose a clean burned-caption default, tune after first render.
3. **Free-tier TTS limits** — if one API key throttles on a full ~20-segment video, do we add simple multi-key rotation (your 10 Google accounts) in Stage 1, or defer? *(Proposed: defer; single key first.)*
4. **Music** — you supply `assets/music.mp3` per project for now (no auto-fetch). Confirm.

---

## Phased Workflow (gates)

- **Phase 1 — Specify:** this document. ← **awaiting your approval**
- **Phase 2 — Plan:** component build order, risks, parallelizable vs sequential, verification checkpoints.
- **Phase 3 — Tasks:** discrete tasks (each ≤5 files) with acceptance + verify steps.
- **Phase 4 — Implement:** TDD, one task at a time.
