# Tooling Decision: Remotion vs HyperFrames vs MoneyPrinterTurbo
### Do you need any of them for YOUR cartoon-history pipeline? Short answer + the build plan.

> Your pipeline = **AI-generated consistent cartoon characters (Nano Banana Pro)** + Gemini TTS + Ken Burns + a few Veo clips → long-form (~7 min) narrated YouTube videos.
>
> The single most important fact: **all three of these tools are about ASSEMBLY/ORCHESTRATION, none of them generate consistent cartoon characters.** Your hard problem (character consistency) is solved upstream in Gemini, before any of these tools touch a frame. So the question is only: *which assembler glues your images + audio into the final video?*

---

## TL;DR verdict

| Tool | What it really is | Fit for YOUR channel | Verdict |
|---|---|---|---|
| **MoneyPrinterTurbo** | Auto **stock-footage** Shorts generator | ❌ Wrong — uses Pexels stock clips, **no AI images, no characters, short-form only** | **Skip.** It fights your whole concept. |
| **HyperFrames** | HTML→video renderer for **motion-graphics** (text/cards/charts) | ⚠️ Partial — great at captions/lower-thirds/animation, but it's **built for typographic shorts**, long-form is "a bigger lift" | Optional, later. |
| **Remotion** | React→video renderer; **code = video**, FFmpeg under the hood | ✅ Best structural fit IF you want a coded, repeatable assembler with native Ken Burns + captions | **The one worth considering.** |
| **Custom FFmpeg pipeline** | Your own bash/Python from the last doc | ✅ Simplest, $0, no license, full control | **Start here.** |

**My recommendation:** **Start with the custom FFmpeg pipeline (already drafted), and graduate to Remotion only when you want programmatic captions/lower-thirds/branding at scale.** Don't use MoneyPrinterTurbo at all. Keep HyperFrames as a "maybe" for animated text overlays.

---

## Why MoneyPrinterTurbo is the wrong tool for you

It's an excellent project — but for a *different* channel type. It auto-generates **stock-footage** TikTok/Shorts:
- ❌ **No AI image generation, no consistent characters** — it pulls clips from Pexels/Pixabay/Coverr. Your entire identity is *custom cartoon characters*. These are opposite philosophies.
- ❌ **Short-form only** (9:16 vertical). You're making ~7-min explainers.
- ✅ The only reusable *ideas*: its stage architecture (script → TTS → subtitles → assemble), Edge-TTS default, and `faster-whisper` for auto-subtitle timing. You can borrow those **patterns**, not the tool.

> You'd spend more time forcing your cartoon images into it than writing your own assembler. Hard skip.

---

## HyperFrames vs Remotion — the real choice (if you go "coded assembler")

Both do the **same core thing**: you write web code (HTML or React), they render it frame-by-frame in **headless Chrome + FFmpeg** to a deterministic MP4. Both are excellent for **captions, lower-thirds, animated text, data cards, transitions** — the polish layer of your videos.

| | **HyperFrames** (HeyGen) | **Remotion** |
|---|---|---|
| Author in | Plain **HTML/CSS/GSAP** | **React/TypeScript** |
| License | **Apache 2.0** — fully free, no thresholds | Free for individual / ≤3-employee org; **company license** above that |
| Best for | Agents writing HTML; motion-graphic shorts | Devs/agents writing React; data-driven video at scale |
| Long-form (16:9, 7 min) | "A bigger lift" — timing math tuned for ~24s shorts | First-class; built for arbitrary length |
| Ken Burns on your images | Yes (CSS transforms) | **Yes, native + zero-cost** (well-documented for exactly this) |
| Maturity / ecosystem | Newer (2026), HeyGen-backed | Older, large ecosystem, **Anthropic "Remotion Skills"** lets Claude write the code |
| Your licensing fit | ✅ Always free | ✅ **Free for you as a solo creator** (individuals qualify even when earning money) |

**For you specifically:** Remotion edges it because (a) **long-form is first-class** (your videos are 7 min, not 24s shorts — HyperFrames is shorts-tuned), (b) Ken Burns + captions are native and battle-tested, and (c) **you're a solo creator → it's free** (the company-license thing only bites at 4+ employees). HyperFrames' edge is the cleaner license and simpler HTML, but its short-form bias works against your format.

⚠️ **Important nuance:** Remotion/HyperFrames render *web code* to video — they're brilliant for **text, motion graphics, captions, transitions, Ken Burns over your images**. They do **not** edit existing footage (no trimming MP4s). So for your **Veo hero clips**, you still drop those into a final FFmpeg concat or a normal editor. Plan: Remotion renders the image+caption+Ken-Burns scenes → FFmpeg stitches in the Veo clips + final encode.

---

## The architecture I recommend (layered, start simple → scale up)

```
                YOUR HARD PART (stays in Gemini, manual, quality-gated)
┌─────────────────────────────────────────────────────────────────┐
│ Nano Banana Pro → consistent cartoon character images (scenes/)   │
│ Veo 3.1         → 2-3 hero motion clips (heroes/)                  │
│ Gemini TTS      → narration.wav  (+ word timings via faster-whisper)│
└─────────────────────────────────────────────────────────────────┘
                                 │  (images + audio + script)
                                 ▼
              ASSEMBLY LAYER  — pick your stage:
   ┌──────────────────────────────┬──────────────────────────────┐
   │ STAGE 1 (now):               │ STAGE 2 (when you want polish):│
   │ Custom FFmpeg/Python         │ Remotion (coded assembler)     │
   │ • zoompan Ken Burns (auto)   │ • Ken Burns + animated captions │
   │ • concat clips + VO + music  │ • branded lower-thirds, cards   │
   │ • burn captions (whisper)    │ • data-driven, version-controlled│
   │ $0, no deps beyond ffmpeg    │ then FFmpeg pass to add Veo +   │
   │                              │ compress (-crf 28)              │
   └──────────────────────────────┴──────────────────────────────┘
                                 ▼
                         final_video.mp4 → YouTube
```

**Why layered:** your moat is the *characters*, not the assembler. Don't over-engineer the glue before you've shipped 5 videos. FFmpeg gets you to "published" fastest; Remotion is the upgrade once you want consistent branded captions/cards across every video and want Claude to generate the scene code for you.

---

## Concrete recommendation

1. **Now:** Build the **custom FFmpeg/Python pipeline** (from `CONSISTENCY-and-PRODUCTION-PIPELINE.md`). One script: `scenes/` + `narration.wav` → Ken Burns clips → concat → captions → rough cut. **$0, no license, runs today.**
2. **Borrow from MoneyPrinterTurbo (ideas only):** use `faster-whisper` for auto subtitle timing, Edge-TTS as a free backup voice. Don't run the tool itself.
3. **Upgrade to Remotion** when you want: animated captions, branded lower-thirds (dates/names), repeatable intro/outro, and Claude-generated scene code via Remotion Skills. It's free for you as a solo creator. Keep an FFmpeg pass after it to splice Veo clips + compress.
4. **HyperFrames:** only if you prefer HTML over React or want its Apache-2.0 cleanliness — but for long-form it's the weaker pick today.
5. **Never:** force your cartoon characters into MoneyPrinterTurbo. Wrong tool.

---

## What "build our own pipeline" should actually mean for you
A thin orchestrator (Python) that calls each stage as a step — you keep the manual quality gate on images:
```
pipeline.py
  ├─ step_script()      # Claude/Gemini API → script.txt   (you edit)
  ├─ step_shotlist()    # script → 20 image prompts
  │      ⏸  MANUAL: generate + curate images in Gemini → scenes/
  ├─ step_tts()         # Gemini TTS API → narration.wav
  ├─ step_captions()    # faster-whisper → captions.srt (timings)
  ├─ step_kenburns()    # ffmpeg zoompan over scenes/ → clips/
  │      ⏸  MANUAL: Veo hero clips in Gemini → heroes/ (crop watermark)
  ├─ step_assemble()    # ffmpeg concat clips+heroes + VO + music + captions
  └─ step_thumbnail()   # Nano Banana Pro prompt → thumb.png
```
This is *your* pipeline. Remotion/HyperFrames would only replace `step_kenburns` + `step_captions` + branded overlays with a nicer coded renderer — a swap-in, not a rewrite.

---

## Sources
- [MoneyPrinterTurbo (GitHub)](https://github.com/harry0703/MoneyPrinterTurbo)
- [Remotion (GitHub)](https://github.com/remotion-dev/remotion) · [Remotion license](https://www.remotion.dev/docs/license)
- [Remotion Skills 2026 — Claude Code integration](https://gaga.art/blog/remotion-skills/)
- [HyperFrames (HeyGen, GitHub)](https://github.com/heygen-com/hyperframes)
- [coleam00/hyperframes-ai-video-generation](https://github.com/coleam00/hyperframes-ai-video-generation)
- [Remotion vs HyperFrames — what each bets on](https://www.jondoesflow.com/post/remotion-vs-hyperframes-programmatic-video)
- [Building a Video Automation Pipeline with Remotion + AI APIs](https://dev.to/comlaterra_38/building-a-video-automation-pipeline-with-remotion-and-ai-apis-4i82)
