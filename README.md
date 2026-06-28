# cpipe — cartoon-history video pipeline

Turn a topic into a faceless "ancient humans" history explainer: AI-drafted script →
Gemini narration → Ken Burns motion on your AI cartoon images → burned captions +
music bed → finished 16:9 MP4. You keep the creative gates (character images, hero
clips); cpipe automates the deterministic rest.

See [SPEC.md](SPEC.md) for the design and [tasks/plan.md](tasks/plan.md) for how it was built.

## Requirements

- **Python 3.11+**
- **ffmpeg + ffprobe** on PATH (tested with ffmpeg 8.1)
- A **Google AI Studio API key** (free tier works) for `draft` and `tts`
- Optional: `faster-whisper` for word-accurate captions

```bash
pip install -r requirements.txt          # runtime: google-genai, PyYAML, python-dotenv
pip install -r requirements-dev.txt       # + pytest, pytest-mock, ruff (for development)
# optional captions engine:
pip install faster-whisper
```

## Setup

Put your key in a **gitignored** `.env` at the repo root:

```
GEMINI_API_KEY=your_key_here
```

Then check everything is wired up:

```bash
python pipeline.py doctor
```

## Per-video workflow

```bash
# 1. Scaffold a project
python pipeline.py new --slug boredom

# 2. Draft the script + image prompts from a topic (LLM), then EDIT script.md by hand
python pipeline.py draft --slug boredom --topic "how ancient humans killed boredom" --force

# 3. Generate one image per segment in Nano Banana Pro using scenes/PROMPTS.md,
#    save each as projects/boredom/scenes/S01.png, S02.png, ...
#    (optional: drop a Veo hero clip at projects/boredom/heroes/S05.mp4)

# 4. See what's still missing
python pipeline.py status --slug boredom

# 5. Build the whole video in one command
python pipeline.py build --slug boredom
#    -> projects/boredom/out/boredom.mp4
```

`build` runs `tts → kenburns → captions → assemble`. It refuses to start if any
segment lacks a `scenes/<id>.png` (or `heroes/<id>.mp4>`) and tells you which. Every
step is idempotent — re-running skips finished work; add `--force` to rebuild.

You can also run the stages individually: `tts`, `kenburns`, `captions`, `assemble`.

## How it fits together

- **`script.md`** is the source of truth. One `## S01 · kind` heading per beat; the
  prose under it is that beat's narration. Aim ~1 sentence (10–18 words) per segment
  ≈ ~12 images/minute. Files map by id: `scenes/S01.png`, `heroes/S01.mp4`,
  `audio/S01.wav`, `clips/S01.mp4`.
- **Per-segment TTS** means each clip's on-screen time equals its own narration — so
  audio and video stay in sync automatically, with no manual timing.
- **`project.yaml`** controls voice, models, resolution/fps, motion, music, captions.

## Project layout

```
projects/<slug>/
  project.yaml   script.md
  scenes/   # YOU: S01.png ...            (manual quality gate)
  heroes/   # YOU: S05.mp4 ... (optional)
  assets/   # music.mp3
  audio/ clips/ build/ out/   # generated
```

## Development

```bash
python -m pytest -q                 # all tests (no network — Gemini SDK is mocked)
python -m ruff check . && python -m ruff format --check .
```

## Notes

- Your API key is sensitive — keep it only in `.env`, and rotate it if it leaks.
- Free-tier TTS/draft have rate limits; a single video's ~12–20 segments is usually fine.
- Stage-2 ideas (Remotion renderer, Veo automation, YouTube upload) are intentionally
  out of scope — see [TOOLING-DECISION-Remotion-vs-HyperFrames-vs-MoneyPrinter.md](TOOLING-DECISION-Remotion-vs-HyperFrames-vs-MoneyPrinter.md).
```
