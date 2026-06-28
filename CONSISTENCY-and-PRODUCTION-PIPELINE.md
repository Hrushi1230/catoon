# Consistency + Full Production Pipeline
### Manual workflow (you control quality) + automated boring parts. Tuned for: 5 Gemini Pro + 10 Google accounts.

> Decisions locked in: **Manual workflow + tools** · **Hybrid motion** (mostly Ken Burns zoom, few real AI clips) · **Code/APIs OK**
>
> Your asset edge: **Gemini Pro = paid Nano Banana Pro (4K images, best free-ish consistency) + Veo 3.1 (image→video)**. You do NOT need to pay for Midjourney, ElevenLabs, or Leonardo. This whole pipeline can run on what you already have.

---

## The pipeline at a glance

```
①  SCRIPT            Claude/Gemini  →  hand-edited           (you)
②  CHARACTER LOCK    Nano Banana Pro → anchor + char sheet   (you, ONCE per character)
③  SCENE IMAGES      Nano Banana Pro → reference the anchor  (you, ~15-25/video)
④  VOICEOVER         Gemini TTS (AI Studio) → narration.wav  (free, can script via API)
⑤  MOTION
    ├─ 90% shots:    FFmpeg zoompan (Ken Burns) → auto       (CODE — batch script)
    └─ ~10% shots:   Veo 3.1 (Gemini) image→video, hero only (you, manual)
⑥  ASSEMBLE          DaVinci Resolve / CapCut: VO + clips + captions + music
⑦  THUMBNAIL/PUBLISH Nano Banana Pro thumbnail → YouTube
```

Cost beyond your Gemini Pro subs: **$0** (FFmpeg, DaVinci, Gemini TTS, Pexels music are all free).

---

# PART 1 — CHARACTER CONSISTENCY (the hard part, solved)

The enemy is **character drift**: the model re-rolls a slightly different face every generation. You beat it with **a locked anchor + trait-locking text + incremental edits**. Nano Banana Pro is genuinely strong at this (Google markets "unprecedented character consistency," and it can hold up to **5 character references + 14 images** in one request).

### Step A — Write a "character bible" (one paragraph, reused verbatim)
Pick exact, *specific* tokens you will repeat **word-for-word** in EVERY prompt. This is "trait locking." Example:

> **CAVEMAN — "Og":** stocky adult male, ~30, warm tan skin, thick black tangled hair to shoulders, heavy black beard, broad flat nose, deep-set brown eyes, single bushy eyebrow ridge, wearing a one-shoulder brown animal-hide tunic, a **bone necklace** (signature accessory), barefoot. Western cartoon style, cel-shaded, clean bold lineart, soft warm palette.

Rules that matter:
- **Never paraphrase.** If it's "brown eyes" once, it's "brown eyes" every time — not "dark eyes."
- **One signature accessory** (the bone necklace) = a high-salience anchor the model latches onto.
- **One style stack only** — "cel-shaded + clean lineart." Don't mix painterly + photoreal.

### Step B — Generate the ANCHOR + CHARACTER SHEET (do this ONCE)
In Gemini (Nano Banana Pro), generate a single multi-view sheet. Prompt template:

```
Create a high-resolution character reference sheet of the SAME character in
[western cartoon style, cel-shaded, clean bold lineart].
Show four views in one image: front view, 3/4 view, side (profile) view, full-body.
Plus a face close-up and a small expression row (neutral, happy, surprised).
Neutral grey background, consistent flat lighting, orthographic projection,
no text, no extra characters.
CHARACTER: [paste the full character-bible paragraph here]
```
Generate 2–3, pick the strongest, **save it** as `character_sheet.png`. This is your character's DNA. Everything downstream references it.

> Tip: also make a **side-by-side** (close-up face left, full body right) — uploading both the sheet and the side-by-side gives the model the best 3D understanding.

### Step C — Generate SCENE images by referencing the anchor
For every scene, **upload `character_sheet.png`** and use this structure:

```
Using the SAME character shown in the reference image (maintain identical facial
features, hair, beard, bone necklace, and proportions):
[SCENE]: Og crouches by a small fire at night inside a cave, painting a red bison
on the wall with his finger, glowing embers, dramatic warm light.
Style: western cartoon, cel-shaded, clean bold lineart, soft warm palette.
Same character, same outfit. No text.
```

Key phrases that do the heavy lifting:
- **"the SAME character shown in the reference image"** — triggers Nano Banana's identity lock.
- **"maintain identical facial features… proportions"** — explicit preservation.
- Repeat the **signature accessory** and **style stack** every time.

### Step D — Change ONE variable at a time
Don't change scene + outfit + emotion all at once. Edit incrementally:
- New scene: *"…same character, now standing on a grassy hill at sunrise."*
- New outfit: *"…same character wearing a thick fur cloak instead of the hide tunic, all facial features identical."*
- Age: *"…same character 20 years older, grey in the beard, same facial structure and brown eyes."*

### Step E — Curate at the 85% rule
You will NOT get 100% across 20 images — nobody does in 2026. Batch 3–5 per scene, **delete anything even slightly off**, keep the best. Budget cleanup time for ~15%; ship. Chasing 100% kills the channel.

### Drift troubleshooting (quick table)
| Problem | Fix |
|---|---|
| Face changes in wide shots | Keep character ≥25% of frame; avoid tiny far shots, or fix with a tighter reframe |
| Details mismatch (necklace gone) | Trust the front view; re-prompt repeating the accessory token |
| Two characters blur together | Generate them in **separate** images, composite in the editor (AI still can't reliably do 2 interacting in 1 shot) |
| Style slowly shifts across video | Re-state the full style stack in every prompt; compare each output to the anchor |
| Across multiple Gemini accounts | The anchor `.png` is portable — upload the **same** `character_sheet.png` on any account to get the same character. Your 5 accounts = 5× the daily generation quota for the same character. |

### Using your 5 Gemini Pro accounts smartly
- The **anchor image is the portability key** — same `.png` → same character on every account.
- Split a video's ~20 scene images across accounts to beat daily rate limits, OR dedicate one account per character if you run multiple recurring characters.
- Keep a `/characters/` folder: `og_sheet.png`, `narrator_sheet.png`, etc. Version them.

---

# PART 2 — VOICEOVER (free, high quality)

**Use Google AI Studio TTS (Gemini 2.5/3.1 Flash TTS).** It's the strongest *free* TTS in 2026 — top of the TTS leaderboard, 30+ voices, 70+ languages, and you can drive it by **API** (you said code is fine).

- For a history channel, pick a **deep, authoritative male voice** and slow it ~0.9× for that documentary feel. Use the **same voice forever** = brand recognition.
- Free tier has rate limits but is plenty for one video's narration.
- **Monetization note:** Google's free TTS is fine to use; ElevenLabs *free* tier forbids monetization (so ignore ElevenLabs unless you later want a specific cloned voice — then it's $5–22/mo).

**Workflow:** paste/POST your final script → generate full narration in one pass → export `narration.wav`. (API lets you batch this across many scripts.) Multi-speaker is supported if you ever want dialogue.

Fallback free options if you hit limits: **Narakeet** (20 free files, no signup), self-hosted **Kokoro/Chatterbox** (unlimited, offline).

---

# PART 3 — MOTION

## 3A — Ken Burns zoom/pan (90% of shots, FFmpeg, fully automated)

This is the "zoom and like" you described — slow zoom/pan on a still image. FFmpeg's `zoompan` filter does it; you batch a whole folder with a script.

**Single image, slow zoom into center (the core command):**
```bash
ffmpeg -i input.png -vf "scale=8000:-1,\
zoompan=z='min(zoom+0.0008,1.25)':d=200:\
x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30" \
-c:v libx264 -t 8 -pix_fmt yuv420p out.mp4
```
What to tune:
- `zoom+0.0008` = zoom **speed** (smaller = slower/calmer; history channels stay slow).
- `min(...,1.25)` = max zoom (1.25 = gentle 25% push-in).
- `d=200` / `-t 8` = duration (200 frames ÷ 30fps ≈ matches an 8s narration beat).
- `scale=8000:-1` first = prevents the jitter/distortion bug (the #1 gotcha).
- Change `x/y` for **pans** instead of center zoom (e.g. pan left→right).

**Batch a whole folder (bash loop):**
```bash
#!/bin/bash
# turn every scene_XX.png into an 8s Ken Burns clip
i=0
for img in scenes/*.png; do
  printf -v n "%03d" $i
  ffmpeg -y -i "$img" -vf "scale=8000:-1,\
zoompan=z='min(zoom+0.0008,1.25)':d=240:\
x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30" \
    -c:v libx264 -t 8 -pix_fmt yuv420p "clips/clip_$n.mp4"
  ((i++))
done
```
For polished output (alternating zoom-in/zoom-out + pans + music sync), use the ready-made tool **`Trekky12/kburns-slideshow`** (Python) or **`tanersener/ffmpeg-video-slideshow-scripts`** — both free on GitHub, both wrap exactly this.

> If you'd rather not touch FFmpeg: DaVinci Resolve (free) and CapCut (free) both do Ken Burns with keyframes — but the script auto-does 20 clips while you sleep.

## 3B — Real AI video (Veo 3.1, the ~10% hero shots)

Your Gemini Pro plan **includes Veo 3.1 image→video**. Use it ONLY for big "wow" moments (the bison bursting to life, fire roaring, a crowd moving) — not every shot.

**How:** In the Gemini app → tool menu → **Videos** → upload your scene image → describe the motion. It animates your still as the first frame → 8-second clip with sound, 16:9 or 9:16.

Prompt with: **Subject + Action + Style + Camera** —
> *"The same cave painting of a bison; the painted bison slowly comes alive and steps off the wall, embers drifting, warm firelight; cartoon style; slow dolly-in, eye-level."*

⚠️ **Two real catches:**
1. **Veo clips have a VISIBLE watermark** (plus invisible SynthID) in the Gemini app. For a clean channel you'll want to **crop it out**, overlay it, or use **Google Flow** which gives more control. Plan for this.
2. Veo is great on objects/scenery/creatures, **weaker on human faces** — so use it for environment/action hero shots, keep character close-ups as Ken Burns stills.

---

# PART 4 — ASSEMBLE + PUBLISH

**Editor: DaVinci Resolve (free)** or CapCut (free).
1. Drop `narration.wav` on the timeline — it's your backbone.
2. Lay the Ken Burns clips + Veo clips to match the narration beats (new visual every 3–6s).
3. Add **burned-in captions** (most watch muted at first) — both editors auto-caption.
4. Lower-third text cards for dates/names ("40,000 BCE", "Royal Game of Ur").
5. Low cinematic **music bed** (free: Pexels/Pixabay/YouTube Audio Library) + subtle SFX (fire crackle, wind).
6. **Thumbnail** in Nano Banana Pro (or Canva): one striking image + 3–5 huge bold words, high contrast.
7. Title = a **question** ("How Did Ancient Humans Kill Boredom?"). Cross-link the sibling video in the end screen.

---

# PART 5 — Putting it together as a repeatable system

A per-video checklist (track in Notion/Sheet — the system matters more than the tools):

- [ ] Pick topic (question-title) + write script (Claude/Gemini → hand-edit, ~1000 words for ~7 min)
- [ ] Break script into ~20 **shot prompts** (one image idea per beat)
- [ ] Generate scene images in Nano Banana Pro, **referencing `character_sheet.png`** (spread across your 5 accounts)
- [ ] Curate to ~20 keepers (85% rule)
- [ ] Generate narration in Gemini TTS → `narration.wav`
- [ ] Run the FFmpeg batch script → `clips/` (Ken Burns)
- [ ] Generate 2–3 Veo hero clips (crop watermark)
- [ ] Assemble in DaVinci + captions + music + lower-thirds
- [ ] Thumbnail + title + description + publish/schedule

**First video: 10–20 hrs. By video ~10: 3–5 hrs. By ~50: 1–2 hrs.** Speed comes from your reusable templates: the character sheet, the FFmpeg script, the DaVinci project template, the thumbnail template.

---

## How automated can this get? (your "fully automatic" curiosity)
With code, you *can* push toward hands-off, but image consistency is the part that resists full automation (you'll want to eyeball each character image). Realistic automation split:
- **Auto today (code):** TTS via API, Ken Burns via FFmpeg batch, assembly via FFmpeg concat, even auto-captions. → A script can take `narration.wav` + a `scenes/` folder and spit out a rough cut.
- **Keep manual:** character image generation + curation (quality gate), Veo hero shots, thumbnail. This is also your **monetization moat** — YouTube demonetizes fully-automated "AI slop," so the human editorial layer is a feature, not a chore.

---

## Sources
- [Ultimate Nano Banana Pro Character Consistency Guide](https://prompting.systems/blog/nano-banana-pro-character-consistency-guide)
- [Google Cloud — Ultimate prompting guide for Nano Banana](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-nano-banana)
- [Google — Nano Banana Pro prompting tips](https://blog.google/products-and-platforms/products/gemini/prompting-tips-nano-banana-pro/)
- [Geeky Gadgets — Character consistency with reference sheets (stills + video)](https://www.geeky-gadgets.com/character-consistency-workflow-reference-sheets/)
- [Google AI Studio TTS review 2026 (Gemini 3.1 Flash TTS)](https://aitoolanalysis.com/google-ai-studio-text-to-speech-review/)
- [Bannerbear — Ken Burns effect with FFmpeg](https://www.bannerbear.com/blog/how-to-do-a-ken-burns-style-effect-with-ffmpeg/)
- [Trekky12/kburns-slideshow (GitHub)](https://github.com/Trekky12/kburns-slideshow)
- [Google — Gemini photo-to-video (Veo)](https://blog.google/products-and-platforms/products/gemini/photo-to-video/)
- [Google AI for Developers — Veo 3.1 video generation](https://ai.google.dev/gemini-api/docs/video)
