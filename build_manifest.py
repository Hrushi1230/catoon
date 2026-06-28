"""Build a durable per-scene asset manifest for a cpipe project.

Every field is EXTRACTED from real project files — nothing is invented:
  - id / kind / motion / narration  <- script.md         (via script_parser)
  - image_prompt                    <- scenesmd/PROMPTS.md (## <id> headings)
  - image_file                      <- scenes/<id>.<ext>   (whichever exists)
  - hero_clip                       <- heroes/<id>.mp4     (if present)
  - audio_file / audio_duration_s   <- audio/<id>.wav + build/timing.json
  - timeline start_s / end_s        <- cumulative of audio durations

Output: projects/<slug>/build/assets.json

Usage:  python build_manifest.py            # slug defaults to "sleep"
        python build_manifest.py <slug>
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from cpipe import config, paths, script_parser


def parse_prompts(prompts_md: Path) -> dict[str, str]:
    """Map segment id -> image prompt text from a `## <id>` / prose markdown file."""
    if not prompts_md.exists():
        return {}
    prompts: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    heading = re.compile(r"^##\s+(S\d+)\b")
    for line in prompts_md.read_text(encoding="utf-8").splitlines():
        m = heading.match(line.strip())
        if m:
            if current:
                prompts[current] = "\n".join(buf).strip()
            current = m.group(1)
            buf = []
        elif current:
            buf.append(line)
    if current:
        prompts[current] = "\n".join(buf).strip()
    return prompts


def build(slug: str) -> Path:
    pp = paths.ProjectPaths.for_slug(slug)
    cfg = config.load_config(pp.project_yaml)
    segments = script_parser.load_segments(pp.script_md)

    prompts = parse_prompts(pp.root / "scenesmd" / "PROMPTS.md")
    if not prompts:
        prompts = parse_prompts(pp.scenes / "PROMPTS.md")  # fallback to canonical location

    timing = {}
    if pp.timing_json.exists():
        timing = json.loads(pp.timing_json.read_text(encoding="utf-8"))

    scenes = []
    clock = 0.0
    for seg in segments:
        # actual image file on disk (preserve real extension)
        img = pp.scene_image(seg.id)
        img_rel = str(img.relative_to(pp.root)).replace("\\", "/") if img.exists() else None

        hero = pp.hero_clip(seg.id)
        hero_rel = str(hero.relative_to(pp.root)).replace("\\", "/") if hero.exists() else None

        wav = pp.audio_wav(seg.id)
        wav_rel = str(wav.relative_to(pp.root)).replace("\\", "/") if wav.exists() else None

        dur = timing.get(seg.id)
        start = round(clock, 3) if dur is not None else None
        end = round(clock + dur, 3) if dur is not None else None
        if dur is not None:
            clock += dur

        scenes.append({
            "id": seg.id,
            "kind": seg.kind,
            "motion": seg.motion,                       # None = use project default
            "narration": seg.text,
            "word_count": seg.word_count,
            "image_prompt": prompts.get(seg.id),        # None if not found
            "image_file": img_rel,
            "image_exists": img.exists(),
            "hero_clip": hero_rel,                       # None if no AI-video clip
            "audio_file": wav_rel,
            "audio_duration_s": dur,
            "timeline_start_s": start,
            "timeline_end_s": end,
        })

    manifest = {
        "project": slug,
        "title": cfg.title,
        "style_prompt": cfg.style_prompt,
        "voice": cfg.voice,
        "resolution": getattr(cfg, "resolution", None),
        "fps": getattr(cfg, "fps", None),
        "segment_count": len(scenes),
        "total_duration_s": round(clock, 3),
        "images_present": sum(1 for s in scenes if s["image_exists"]),
        "hero_clips_present": sum(1 for s in scenes if s["hero_clip"]),
        "audio_present": sum(1 for s in scenes if s["audio_file"]),
        "source_files": {
            "script": "script.md",
            "prompts": "scenesmd/PROMPTS.md",
            "categories": "scenesmd/CATEGORIES.md",
            "hero_shots": "VIDEO.md",
            "timing": "build/timing.json",
        },
        "scenes": scenes,
    }

    out = pp.build / "assets.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    slug = sys.argv[1] if len(sys.argv) > 1 else "sleep"
    path = build(slug)
    data = json.loads(path.read_text(encoding="utf-8"))
    print(f"manifest: {path}")
    print(f"  segments:     {data['segment_count']}")
    print(f"  images:       {data['images_present']}/{data['segment_count']}")
    print(f"  hero clips:   {data['hero_clips_present']}")
    print(f"  audio:        {data['audio_present']}/{data['segment_count']}")
    print(f"  prompts:      {sum(1 for s in data['scenes'] if s['image_prompt'])}/{data['segment_count']}")
    print(f"  total runtime {data['total_duration_s']}s ({data['total_duration_s']/60:.1f} min)")
