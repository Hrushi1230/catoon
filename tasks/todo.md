# Tasks: `cpipe` Stage-1 (Phase 3 breakdown)

> Source: [tasks/plan.md](plan.md) · [SPEC.md](../SPEC.md). Each task ≤5 files, vertically sliced, with acceptance + verification.
> **✅ ALL PHASES COMPLETE (Checkpoints A–E passed).** Stage-1 done: 78 tests green, ruff clean, core coverage ≥80%, full pipeline verified live (draft → tts → kenburns → captions → assemble).

---

## Phase 0 — Foundation & walking skeleton

- [x] **T1 — Repo scaffold + `doctor` + ffmpeg wrapper**
  - Acceptance: package imports; `python pipeline.py doctor` reports OK/missing for ffmpeg, ffprobe, Python deps, and `GEMINI_API_KEY`; `ffmpeg.run()` (arg-list, logged, raises on non-zero) and `ffmpeg.ffprobe_duration()` implemented.
  - Verify: `python pipeline.py doctor`; `pytest tests/test_ffmpeg.py` (mock subprocess; parse a sample ffprobe output).
  - Files: `pipeline.py`, `cpipe/__init__.py`, `cpipe/cli.py`, `cpipe/ffmpeg.py`, `requirements.txt`

- [x] **T2 — Motion math + Ken Burns command builder (pure, tested)**
  - Acceptance: `motion.py` presets (`zoom_in`, `zoom_out`, `pan_lr`, `pan_rl`, `alternate`); `kenburns_cmd()` returns a correct arg list; zoom step reaches `max_zoom` exactly at the final frame; pre-scale included (R1).
  - Verify: `pytest tests/test_motion.py tests/test_kenburns_cmd.py` (assert arg strings + zoom-at-last-frame; no ffmpeg run).
  - Files: `cpipe/motion.py`, `cpipe/kenburns.py`, `tests/test_motion.py`, `tests/test_kenburns_cmd.py`

- [x] **T3 — Walking skeleton: render clips + concat → silent video**
  - Acceptance: `render_clip(image, duration)` produces a clip of exact duration; `assemble.concat()` joins clips into one silent MP4; 2 fixtures + given durations → MP4 with duration = sum (±1 frame).
  - Verify: `pytest tests/test_assemble_smoke.py` (real ffmpeg on tiny PNGs; auto-skip + clear marker if ffmpeg absent).
  - Files: `cpipe/kenburns.py` (render fn), `cpipe/assemble.py`, `cpipe/cli.py` (wire `kenburns`/`assemble`), `tests/test_assemble_smoke.py`, `tests/fixtures/`
  - **▶ Checkpoint A**

---

## Phase 1 — Project model & lifecycle

- [x] **T4 — Config + paths + templates + `new`**
  - Acceptance: `new --slug X` scaffolds `projects/X/` tree from templates; `ProjectConfig` loads `project.yaml` with documented defaults + overrides + validation; `paths.py` resolves all project subdirs.
  - Verify: `python pipeline.py new --slug demo`; `pytest tests/test_config.py`.
  - Files: `cpipe/config.py`, `cpipe/paths.py`, `templates/` (project.yaml, script.md, PROMPTS.md), `cpipe/cli.py` (new), `tests/test_config.py`

- [x] **T5 — `script.md` parser + `status`**
  - Acceptance: parse `## Sxx · kind {motion=...}` headings + prose → `[Segment]`; handle malformed input gracefully; `status` prints a per-segment table of text/image/audio/clip presence (the manual quality gate).
  - Verify: `pytest tests/test_script_parser.py`; `python pipeline.py status --slug demo`.
  - Files: `cpipe/script_parser.py`, `cpipe/cli.py` (status), `tests/test_script_parser.py`, `tests/fixtures/sample_script.md`
  - **▶ Checkpoint B**

---

## Phase 2 — Audio (real per-segment TTS)

- [x] **T6 — Per-segment TTS (`tts`) + timing cache; wire durations into assembly**
  - Acceptance: `gemini.synthesize_segment()` (mockable) writes `audio/<id>.wav` per segment; durations cached to `build/timing.json`; `kenburns`/`assemble` use each segment's audio duration as its clip length; final video is narrated and **A/V in sync to the last segment** (R2).
  - Verify: `pytest tests/test_tts.py` (mock SDK; assert wav + timing written; sync tolerance check); manual real-API run optional.
  - Files: `cpipe/gemini.py`, `cpipe/cli.py` (tts), `cpipe/assemble.py` (mux narration), `cpipe/paths.py` (timing), `tests/test_tts.py`
  - **▶ Checkpoint C**

---

## Phase 3 — Polish layers (independent adds)

- [x] **T7 — Captions (whisper + fallback) + burn-in**
  - Acceptance: `captions.py` builds SRT via faster-whisper (lazy import) with a `segment`-level fallback and a `none` option; `assemble` burns the SRT; `doctor` notes whisper availability.
  - Verify: `pytest tests/test_captions.py` (fallback path covered; whisper path skipped if absent).
  - Files: `cpipe/captions.py`, `cpipe/assemble.py` (burn), `cpipe/cli.py` (captions), `tests/test_captions.py`

- [x] **T8 — Music bed ducking**
  - Acceptance: `assemble` mixes `assets/music.mp3` under the narration at `music_gain_db` (lowered/ducked); absent music is skipped cleanly.
  - Verify: `pytest tests/test_assemble_cmd.py` (filtergraph builder asserts); smoke with a short music fixture.
  - Files: `cpipe/assemble.py`, `tests/test_assemble_cmd.py`

- [x] **T9 — Hero clip override**
  - Acceptance: when `heroes/<id>.mp4` exists, that segment uses the hero clip (scaled to size, trimmed/padded to the segment's audio duration) instead of a Ken Burns still.
  - Verify: `pytest tests/test_hero_override.py` (selection logic + trim/pad cmd builder).
  - Files: `cpipe/clips.py` (selection helper) or `cpipe/kenburns.py`, `cpipe/assemble.py`, `tests/test_hero_override.py`
  - **▶ Checkpoint D**

---

## Phase 4 — Authoring assist & ship

- [x] **T10 — `draft` (LLM) + `PROMPTS.md`**
  - Acceptance: `draft --topic "..."` calls `gemini.draft_script()` (mockable) → segmented `script.md` targeting **~12 images/min** (≈1 sentence/segment) + `scenes/PROMPTS.md` (per-segment image prompts that reuse `style_prompt`/character bible); unverifiable facts flagged `[UNVERIFIED]`.
  - Verify: `pytest tests/test_draft.py` (mock SDK; assert segment count/format + prompts written); manual review of output.
  - Files: `cpipe/gemini.py` (draft fn), `cpipe/cli.py` (draft), `templates/PROMPTS.md`, `tests/test_draft.py`

- [x] **T11 — `build` chain + idempotency + validation + README + coverage**
  - Acceptance: `build` runs tts→kenburns→captions→assemble, skips outputs newer than inputs, `--force` rebuilds; **fails with a per-segment missing-`scenes/` list**; README documents the per-video workflow + API-key setup; `.gitignore` excludes secrets/media/caches; `ruff check` clean; core modules ≥80% covered.
  - Verify: `python pipeline.py build --slug demo` on a 3–4 segment real project; `pytest --cov=cpipe`; `ruff check .`.
  - Files: `cpipe/cli.py` (build orchestration), `cpipe/paths.py` (freshness check), `README.md`, `.gitignore`, `tests/test_build.py`
  - **▶ Checkpoint E**

---

## Progress map

```
Phase 0  [ T1 ][ T2 ][ T3 ]──▶ A
Phase 1  [ T4 ][ T5 ]────────▶ B
Phase 2  [ T6 ]──────────────▶ C
Phase 3  [ T7 ][ T8 ][ T9 ]──▶ D
Phase 4  [ T10 ][ T11 ]──────▶ E   = DONE (Stage-1)
```
