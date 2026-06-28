# Hero Clips — How Did Ancient Humans Sleep?
## Image-to-Video prompts (Veo 3.1 in Google Flow)

**The golden rule of image-to-video:**
Your `Sxx.png` first frame already defines *what everything looks like*. So the prompt must NOT describe the scene again — only **what moves**, **how the camera moves**, and **how fast**. Re-describing the scene makes Veo re-draw it and your cartoon style drifts.

Each prompt below is written in 4 short parts:
- **Subject** — what the people/objects in frame do
- **Camera** — the one camera move (pick ONE, never two)
- **Atmosphere** — small ambient motion that adds life (dust, smoke, flicker)
- **Pace** — always slow; this is a calm channel

**Settings every time:** 16:9 · 1x · 6–8 sec · **Veo 3.1 (Fast to test, Quality for keeper)** · audio OFF.

---

## CLIP 1 — S01 · Hook opener
**First frame:** `scenes/S01.png` → **Output:** `heroes/S01.mp4`
**Narration:** *"Tonight, you will lie down in the dark and attempt something genuinely strange."*

**Prompt:**
> **Subject:** the sleeping figure stays still, breathing slowly — chest rising and falling once, eyes already closed.
> **Camera:** one slow push-in toward the figure, drifting closer the whole shot. No tilt, no pan.
> **Atmosphere:** faint dust motes drift through the air; the light dims a touch toward the end.
> **Pace:** extremely slow and calm, single continuous move, no cuts. 6 seconds.

---

## CLIP 2 — S18 · The whole household wakes
**First frame:** `scenes/S18.png` → **Output:** `heroes/S18.mp4`
**Narration:** *"And quietly, naturally, with no alarm at all, the whole household wakes up."*

**Prompt:**
> **Subject:** the two figures in bed slowly open their eyes and gently sit up — calm, unstartled, no sudden movement.
> **Camera:** a slow pan left to right across the room as they wake.
> **Atmosphere:** the fire in the hearth flickers softly, its glow shifting on the walls.
> **Pace:** slow and fluid, peaceful mood, no jerk. 7 seconds.

---

## CLIP 3 — S28 · The night split in two
**First frame:** `scenes/S28.png` → **Output:** `heroes/S28.mp4`
**Narration:** *"For thousands of years, the human night came quietly split clean in two."*

**Prompt:**
> **Subject:** everything is still except one small lantern that bobs gently as it moves between the dark houses.
> **Camera:** a slow aerial drift left to right over the rooftops, as if floating above the sleeping town.
> **Atmosphere:** thin clouds slide slowly past the moon; a couple of window-lights flicker faintly.
> **Pace:** smooth, weightless, dreamlike. 6 seconds.

---

## CLIP 4 — S72 · The story takes a turn
**First frame:** `scenes/S72.png` → **Output:** `heroes/S72.mp4`
**Narration:** *"But here the story takes a turn that genuinely surprised the scientists."*

**Prompt:**
> **Subject:** the scientist's expression slowly shifts from focused to surprised — eyebrows lifting, eyes widening slightly.
> **Camera:** a slow zoom in toward the face, ending tight on the eyes.
> **Atmosphere:** the data screen behind glows steadily; a sheet of paper shifts faintly.
> **Pace:** slow and deliberate, building quietly. 6 seconds.

---

## CLIP 5 — S116 · The ancient bed is burned
**First frame:** `scenes/S116.png` → **Output:** `heroes/S116.mp4`
**Narration:** *"And when a mat grew old and dirty, they burned it to destroy the pests."*

**Prompt:**
> **Subject:** the pile of grass matting catches fire — flames rising steadily, controlled, not wild; embers lifting off it.
> **Camera:** a slow pull-back away from the fire, gradually revealing more of the dark cave around it.
> **Atmosphere:** sparks and thin smoke drift upward; firelight pulses warmly on the cave walls.
> **Pace:** slow and cinematic, the fire the only fast-moving element. 7 seconds.

---

## CLIP 6 — S130 · The camp asleep is the danger
**First frame:** `scenes/S130.png` → **Output:** `heroes/S130.mp4`
**Narration:** *"A whole camp asleep at once is simply a meal waiting to be found."*

**Prompt:**
> **Subject:** the sleeping figures stay perfectly still; in the darkness beyond them, two glowing eyes slowly appear and shift sideways.
> **Camera:** holds still, then an almost invisible slow push-in toward the sleepers.
> **Atmosphere:** the embers pulse faintly; everything else stays black and tense.
> **Pace:** very slow, dread building, no sudden motion. 7 seconds.

---

## CLIP 7 — S157 · Payoff — they were like you
**First frame:** `scenes/S157.png` → **Output:** `heroes/S157.mp4`
**Narration:** *"The people who slept by those ancient fires were far more like you than you'd think."*

**Prompt:**
> **Subject:** on the ancient side the fire flickers; on the modern side the figure breathes slowly — both calm and still.
> **Camera:** a slow pull-back revealing both halves of the frame, then a gentle dissolve as the two warm lights blend into one.
> **Atmosphere:** firelight and lamplight both glow and merge; soft warm haze over everything.
> **Pace:** slow, emotional, the final breath of the video. 8 seconds.

---

## Generation order & credits

| Priority | Clip | Why this order |
|----------|------|----------------|
| 1 | **S01** | Simplest — generate first to confirm style holds before spending credits |
| 2 | S18 | Easy — two figures + pan |
| 3 | S72 | Easy — single face zoom |
| 4 | S28 | Medium — aerial drift |
| 5 | S130 | Medium — glowing eyes in black |
| 6 | S116 | Hard — fire + smoke particles |
| 7 | S157 | Hardest — pull-back + dissolve, save for last |

Test each on **Veo 3.1 - Fast** first. If the motion + style look right, regenerate the keeper on **Veo 3.1 - Quality**. Avoid **Omni Flash** — it watermarks.

---

## cpipe hero swap

```
heroes/
  S01.mp4   S18.mp4   S28.mp4   S72.mp4
  S116.mp4  S130.mp4  S157.mp4
```
cpipe reads `heroes/` automatically at the kenburns stage — fits each clip to its narration length. No config change needed.

---

## Before `cpipe build`

1. **Rotate the Gemini API key** (old one was exposed in chat) → put fresh key in `.env` as `GEMINI_API_KEY=...`
2. `python pipeline.py doctor --slug sleep` — confirm key loads
3. `tts` → `kenburns` → `captions` → `assemble` → `build`
