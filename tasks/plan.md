# Plan: `cpipe` Stage-1 Build (Phase 2)

> Status: **DRAFT — awaiting human review.** Derived from [SPEC.md](../SPEC.md). Scope = Stage-1 FFmpeg orchestrator only (Remotion, Veo automation, auto-upload deferred).
> Task checklist lives in [tasks/todo.md](todo.md).

---

## 1. Scope recap (what we're building)

A Python CLI (`cpipe`, run via `python pipeline.py <cmd>`) that turns an **edited `script.md` + a complete `scenes/` folder** into a finished 16:9 narrated MP4. Core invariant: **1 image = 1 segment = 1 narration beat**, and **per-segment TTS sets each image's on-screen duration** (no manual timing). Creative gates (images, hero clips) stay manual.

Pacing rule baked into the `draft` step: target **~12 images/minute** (≈ one sentence / 10–18 words per segment).

---

## 2. Dependency graph

```
            paths.py ──────────────┐
              │                     │
ffmpeg.py ────┼──► kenburns.py ──┐  │
   │          │       ▲          │  │
   │      motion.py ──┘          ▼  ▼
   │                          assemble.py ──► cli.py ──► pipeline.py
   │      config.py ─────────────▲  ▲  ▲
   │          ▲                  │  │  │
   └──────────┘   script_parser ─┘  │  │
                  gemini.py ─────────┘  │   (tts + draft)
                  captions.py ──────────┘   (whisper + fallback)
```

**Foundational (no internal deps):** `paths`, `ffmpeg` (subprocess), `motion` (pure), `script_parser` (pure).
**Mid-layer:** `config` (← paths), `kenburns` (← motion, ffmpeg, config), `gemini` (← config), `captions` (← ffmpeg).
**Top:** `assemble` (← ffmpeg, config, paths, clips), `cli` (← all), `pipeline.py` (launcher).

**Critical path / highest risk:** `ffmpeg → motion → kenburns → assemble` (the FFmpeg correctness — zoompan timing, A/V sync, Windows filter escaping). Build and prove this **first** with fixtures, before any API work.

---

## 3. Build order — vertical slices

Each slice delivers a **complete runnable path**, not a horizontal layer. Walking skeleton first (images+audio → video), then thin capability adds.

| Phase | Slice | Delivers |
|---|---|---|
| **0 Foundation** | T1–T3 | `doctor` + the walking skeleton: fixture images + given durations → silent Ken Burns video |
| **1 Project model** | T4–T5 | `new` scaffold, config, `script.md` parser, `status` quality-gate dashboard |
| **2 Audio** | T6 | Per-segment TTS → narrated video (real durations drive clip lengths) |
| **3 Polish** | T7–T9 | Captions, ducked music, hero-clip override |
| **4 Authoring + ship** | T10–T11 | LLM `draft` + image prompts; `build` chain, idempotency, validation, README, coverage |

Rationale: T1–T3 de-risk the hardest part (FFmpeg) with zero API/cost. Everything after is additive and independently verifiable. T6 is the first slice needing the API (mocked in tests).

---

## 4. Risks & mitigations

| # | Risk | Likelihood | Mitigation | Caught by |
|---|---|---|---|---|
| R1 | **zoompan jitter / aspect distortion** | High | Pre-scale `scale=8000:-1` before zoompan; output fixed `s=WxH` | T2/T3 smoke render |
| R2 | **Clip length ≠ audio length → A/V desync** across concat | High | Compute frames = `round(dur*fps)`; build each clip to exact duration; tolerance ±1 frame; assert in test | T6 checkpoint C |
| R3 | **Windows filter-string escaping** (commas/quotes/colons in `-vf`) | Med | Arg-list subprocess, never `shell=True`; keep filter as one arg; test on Windows | T1/T3 |
| R4 | **Gemini: consumer Pro ≠ API key; voice/model IDs drift** | Med | `doctor` validates key; IDs in `project.yaml`; mock SDK in tests; document key setup | T1, T6 |
| R5 | **faster-whisper heavy download / Windows install** | Med | Lazy import; `caption_engine: segment\|none` fallback; never required for `build` | T7 |
| R6 | **TTS free-tier rate limit on ~20 segments** | Med | Sequential calls + retry/backoff; resumable (skip existing wavs); multi-key rotation deferred | T6 |
| R7 | **Music duck filtergraph complexity** | Low | Start with simple volume-lowered bed; sidechain optional; cmd-builder unit-tested | T8 |
| R8 | **Scope creep into Stage-2 (Remotion/Veo auto)** | Med | Spec boundary; these are explicitly deferred; reject in review | review gate |

---

## 5. Verification checkpoints (gates between phases)

- **✅ Checkpoint A (after T3):** `kenburns` + `assemble` turn 2 fixture PNGs + given durations into one silent MP4 whose duration = sum of durations (±1 frame). No API, no network.
- **✅ Checkpoint B (after T5):** `new` scaffolds a project; `script.md` parses to the right segment list; `status` correctly reports which segments are missing image/audio/clip.
- **✅ Checkpoint C (after T6):** `tts` produces one WAV per segment; final assembled video is narrated and **A/V stays in sync to the last segment** (R2 closed).
- **✅ Checkpoint D (after T9):** full automated assembly — captions burned, music ducked under voice, a present `heroes/<id>.mp4` overrides its segment.
- **✅ Checkpoint E (after T11):** end-to-end `build` on a real mini-project (3–4 segments); fails loudly on a missing scene; reruns are idempotent; `ruff` clean; core modules ≥80% covered; **no test touches the network**.

Each checkpoint is a stop-and-review gate — do not start the next phase until the current checkpoint passes.

---

## 6. Definition of done (Stage-1)

All 9 SPEC success criteria pass, all 5 checkpoints green, `tasks/todo.md` fully checked, README documents the per-video workflow + API-key setup. Stage-2 (Remotion/Veo/upload) remains documented-but-unbuilt.

---

## 7. Parallelizable vs sequential

- **Sequential (critical path):** T1 → T2 → T3 (each builds on the last).
- **Parallelizable after T3:** T4 (config/scaffold) and T5 (parser) are independent of each other; T7/T8/T9 (polish) are independent adds once T6 lands and can be done in any order.
- **Must come last:** T11 (`build` chain) depends on all step-commands existing.
