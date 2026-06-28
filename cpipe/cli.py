"""Command-line entry point for cpipe (Stage-1, complete).

Commands:
- ``doctor``   — verify the environment (ffmpeg/ffprobe, optional deps, API key).
- ``demo``     — self-contained smoke test: image→motion→video skeleton end-to-end.
- ``new``      — scaffold a new ``projects/<slug>/`` tree from the templates.
- ``draft``    — LLM-draft script.md + scenes/PROMPTS.md for a topic (quick auto path).
- ``segment``  — split a pasted prose script.txt into numbered scenes (bring-your-own).
- ``prompts``  — LLM-generate one image prompt per scene into scenes/PROMPTS.md.
- ``status``   — per-segment readiness dashboard (text / image / audio / clip).
- ``tts``      — synthesize per-segment narration + cache durations.
- ``kenburns`` — render a clip per segment (Ken Burns still, or hero override).
- ``captions`` — generate build/captions.srt (whisper | segment | none).
- ``assemble`` — concat clips + narration, burn captions, duck music → final video.
- ``build``    — run tts → kenburns → captions → assemble as one validated chain.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import sys
import tempfile
from pathlib import Path

from . import (
    __version__,
    assemble,
    captions,
    config,
    ffmpeg,
    gemini,
    kenburns,
    paths,
    script_parser,
    segmenter,
)


def _check_import(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def cmd_doctor(_args: argparse.Namespace) -> int:
    """Report environment readiness; exit non-zero if a core requirement is missing."""
    core_ok = True
    rows: list[tuple[str, bool, str]] = []

    py_ok = sys.version_info >= (3, 11)
    rows.append(("python >= 3.11", py_ok, platform.python_version()))
    core_ok &= py_ok

    for tool in ("ffmpeg", "ffprobe"):
        ok = ffmpeg.have(tool)
        rows.append((tool, ok, "on PATH" if ok else "NOT FOUND"))
        core_ok &= ok

    # Optional dependencies — informational, not required to reach Checkpoint A.
    for mod, note in (
        ("google.genai", "needed for tts/draft (T6+)"),
        ("yaml", "needed for project config (T4+)"),
        ("dotenv", "optional .env loading"),
        ("faster_whisper", "optional captions engine (T7)"),
    ):
        rows.append((mod, _check_import(mod), note))

    key = os.environ.get("GEMINI_API_KEY")
    rows.append(("GEMINI_API_KEY", bool(key), "set" if key else "unset (needed for T6+)"))

    width = max(len(name) for name, _, _ in rows)
    print("cpipe doctor\n" + "=" * 40)
    for name, ok, note in rows:
        mark = "OK " if ok else "-- "
        print(f"[{mark}] {name.ljust(width)}  {note}")
    print("=" * 40)
    if core_ok:
        print("Core requirements satisfied (ffmpeg/ffprobe/python). Ready for Checkpoint A.")
        return 0
    print("Missing a core requirement above. Install it and re-run `doctor`.")
    return 1


def cmd_demo(args: argparse.Namespace) -> int:
    """Render a 2-clip Ken Burns video from synthetic images and report duration."""
    if not (ffmpeg.have("ffmpeg") and ffmpeg.have("ffprobe")):
        print("demo requires ffmpeg + ffprobe on PATH; run `doctor` first.")
        return 1

    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    fps, size, dur = args.fps, args.size, args.duration

    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        specs = [("testsrc2", "zoom_in"), ("smptebars", "pan_lr")]
        clips: list[Path] = []
        for i, (pattern, motion_name) in enumerate(specs):
            img = ffmpeg.make_test_image(tmpdir / f"img_{i}.png", pattern=pattern, size=size)
            clip = kenburns.render_clip(
                img,
                tmpdir / f"clip_{i}.mp4",
                duration_s=dur,
                fps=fps,
                size=size,
                motion_name=motion_name,
                index=i,
                # Keep the demo fast: prescale only needs to exceed the output width.
                prescale_w=max(int(size.split("x")[0]) * 4, 1280),
            )
            clips.append(clip)
        assemble.concat(clips, out, workdir=tmpdir)

    total = ffmpeg.ffprobe_duration(out)
    expected = len(clips) * dur
    print(f"demo video written: {out}")
    print(f"clips: {len(clips)} x {dur:.2f}s  ->  total {total:.2f}s (expected ~{expected:.2f}s)")
    return 0


def _title_from_slug(slug: str) -> str:
    return slug.replace("-", " ").replace("_", " ").title()


def cmd_new(args: argparse.Namespace) -> int:
    """Scaffold projects/<slug>/ from templates."""
    pp = paths.ProjectPaths.for_slug(args.slug)
    if pp.root.exists() and not args.force:
        print(f"project already exists: {pp.root}  (use --force to add missing files)")
        return 1

    for d in pp.subdirs():
        d.mkdir(parents=True, exist_ok=True)

    tdir = paths.templates_dir()
    title = _title_from_slug(args.slug)
    created: list[Path] = []
    files = (
        ("project.yaml", pp.project_yaml),
        ("script.md", pp.script_md),
        ("script.txt", pp.script_txt),
    )
    for tmpl_name, dest in files:
        if dest.exists() and not args.force:
            continue
        content = (tdir / tmpl_name).read_text(encoding="utf-8").replace("{{TITLE}}", title)
        dest.write_text(content, encoding="utf-8")
        created.append(dest)

    print(f"scaffolded project: {pp.root}")
    for d in pp.subdirs():
        print(f"  dir   {d.relative_to(pp.root.parent)}/")
    for f in created:
        print(f"  file  {f.relative_to(pp.root.parent)}")
    print("\nNext: paste your script into script.txt and run `segment`,")
    print("or edit script.md directly. Then `prompts`, generate images, and `build`.")
    return 0


def cmd_draft(args: argparse.Namespace) -> int:
    """Draft a segmented script.md + scenes/PROMPTS.md for a topic (LLM)."""
    pp = paths.ProjectPaths.for_slug(args.slug)
    if not pp.root.exists():
        raise SystemExit(f"no such project: {pp.root}  (run `new --slug {args.slug}` first)")
    cfg = config.load_config(pp.project_yaml)
    if pp.script_md.exists() and not args.force:
        raise SystemExit(f"{pp.script_md} exists; pass --force to overwrite with a fresh draft")

    print(f"drafting script for {args.topic!r} (model {cfg.script_model})...")
    data = gemini.draft_script(args.topic, style_prompt=cfg.style_prompt, model=cfg.script_model)
    segs = data["segments"]
    pp.script_md.write_text(gemini.render_script_md(data["title"], segs), encoding="utf-8")
    pp.scenes.mkdir(parents=True, exist_ok=True)
    pp.prompts_md.write_text(gemini.render_prompts_md(data["title"], segs), encoding="utf-8")

    print(f"draft: {data['title']!r} - {len(segs)} segments")
    print(f"  wrote {pp.script_md}")
    print(f"  wrote {pp.prompts_md}")
    print("Next: review/edit script.md, then generate scenes/<id>.png from PROMPTS.md.")
    return 0


def cmd_segment(args: argparse.Namespace) -> int:
    """Split a pasted prose script (script.txt) into numbered scenes (script.md)."""
    pp = paths.ProjectPaths.for_slug(args.slug)
    if not pp.root.exists():
        raise SystemExit(f"no such project: {pp.root}  (run `new --slug {args.slug}` first)")
    cfg = config.load_config(pp.project_yaml)
    raw = pp.script_txt.read_text(encoding="utf-8").strip() if pp.script_txt.exists() else ""
    if not raw:
        raise SystemExit(f"paste your script into {pp.script_txt} first, then re-run `segment`")
    if pp.script_md.exists() and not args.force:
        raise SystemExit(f"{pp.script_md} exists; pass --force to overwrite from script.txt")

    if args.target_words:
        target_words = args.target_words
    else:
        seconds = args.target_seconds or cfg.target_seconds_per_image
        target_words = segmenter.words_for_seconds(seconds)

    segments = segmenter.segment_text(raw, target_words=target_words)
    if not segments:
        raise SystemExit("no scenes produced (script.txt appears empty)")
    pp.script_md.write_text(gemini.render_script_md(cfg.title, segments), encoding="utf-8")

    total_words = sum(len(s["text"].split()) for s in segments)
    est_min = total_words / segmenter.DEFAULT_WPM
    print(f"segmented into {len(segments)} scenes (~{target_words} words each)")
    print(f"  ~{est_min:.1f} min narration, ~{len(segments)} images to generate")
    print(f"  wrote {pp.script_md}")
    print("Next: review/edit script.md, then `prompts` to write image prompts.")
    return 0


def cmd_prompts(args: argparse.Namespace) -> int:
    """LLM-generate one image prompt per scene into scenes/PROMPTS.md (batched)."""
    pp, cfg, segments = _load_project(args.slug)
    if pp.prompts_md.exists() and not args.force:
        raise SystemExit(f"{pp.prompts_md} exists; pass --force to regenerate")

    seg_dicts = [{"id": s.id, "kind": s.kind, "text": s.text} for s in segments]
    batch = max(1, args.batch)
    by_id: dict[str, str] = {}
    failures = 0
    for start in range(0, len(seg_dicts), batch):
        chunk = seg_dicts[start : start + batch]
        ids = f"{chunk[0]['id']}..{chunk[-1]['id']}"
        print(f"  prompts {ids} ({len(chunk)} scenes)...")
        try:
            for item in gemini.draft_image_prompts(
                chunk, style_prompt=cfg.style_prompt, model=cfg.script_model
            ):
                by_id[item["id"]] = item["image_prompt"]
        except gemini.GeminiError as exc:
            failures += 1
            print(f"    batch {ids} failed: {exc}")

    # Fill any gaps with a style-only fallback so every scene has a prompt.
    out_segments = [
        {"id": s.id, "image_prompt": by_id.get(s.id, f"{s.text} {cfg.style_prompt}")}
        for s in segments
    ]
    pp.scenes.mkdir(parents=True, exist_ok=True)
    pp.prompts_md.write_text(gemini.render_prompts_md(cfg.title, out_segments), encoding="utf-8")

    have = sum(1 for s in segments if s.id in by_id)
    fallback = len(segments) - have
    print(f"prompts: {have}/{len(segments)} from LLM, {fallback} fallback, {failures} batch errors")
    print(f"  wrote {pp.prompts_md}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """Show a per-segment readiness table (text / image / audio / clip)."""
    pp = paths.ProjectPaths.for_slug(args.slug)
    if not pp.root.exists():
        print(f"no such project: {pp.root}  (run `new --slug {args.slug}` first)")
        return 1

    title = args.slug
    try:
        title = config.load_config(pp.project_yaml).title
    except config.ConfigError as exc:
        print(f"warning: {exc}")

    try:
        segments = script_parser.load_segments(pp.script_md)
    except script_parser.ScriptParseError as exc:
        print(f"cannot read script: {exc}")
        return 1

    def mark(ok: bool) -> str:
        return "Y" if ok else "-"

    print(f"status: {title}  ({len(segments)} segments)")
    header = f"{'ID':<5} {'KIND':<7} {'WORDS':>5} {'~SEC':>5}  IMG AUD CLIP HERO"
    print(header)
    print("-" * len(header))

    have = {"img": 0, "aud": 0, "clip": 0}
    total_sec = 0.0
    for seg in segments:
        img = pp.has_scene_image(seg.id)
        aud = pp.audio_wav(seg.id).exists()
        clip = pp.clip_mp4(seg.id).exists()
        hero = pp.has_hero_clip(seg.id)
        have["img"] += img
        have["aud"] += aud
        have["clip"] += clip
        sec = seg.estimated_seconds()
        total_sec += sec
        print(
            f"{seg.id:<5} {seg.kind:<7} {seg.word_count:>5} {sec:>5.1f}"
            f"   {mark(img)}   {mark(aud)}   {mark(clip)}   {mark(hero)}"
        )

    n = len(segments)
    print("-" * len(header))
    print(
        f"images {have['img']}/{n}   audio {have['aud']}/{n}   clips {have['clip']}/{n}   "
        f"est. runtime ~{total_sec:.0f}s ({total_sec / 60:.1f} min)"
    )
    if have["img"] < n:
        missing = [s.id for s in segments if not pp.has_scene_image(s.id)]
        print(f"missing images: {', '.join(missing)}")
    return 0


def _load_project(slug: str) -> tuple[paths.ProjectPaths, config.ProjectConfig, list]:
    """Load paths + config + parsed segments for *slug*, or exit with a clear error."""
    pp = paths.ProjectPaths.for_slug(slug)
    if not pp.root.exists():
        raise SystemExit(f"no such project: {pp.root}  (run `new --slug {slug}` first)")
    cfg = config.load_config(pp.project_yaml)
    segments = script_parser.load_segments(pp.script_md)
    return pp, cfg, segments


def cmd_tts(args: argparse.Namespace) -> int:
    """Synthesize one WAV per segment and cache durations to build/timing.json."""
    pp, cfg, segments = _load_project(args.slug)
    pp.audio.mkdir(parents=True, exist_ok=True)

    timing: dict[str, float] = {}
    made = skipped = 0
    for seg in segments:
        wav = pp.audio_wav(seg.id)
        if wav.exists() and not args.force:
            skipped += 1
        else:
            print(f"  tts {seg.id} ({seg.word_count} words)...")
            gemini.synthesize_segment(seg.text, wav, voice=cfg.voice, model=cfg.tts_model)
            made += 1
        timing[seg.id] = round(ffmpeg.ffprobe_duration(wav), 3)

    pp.timing_json.parent.mkdir(parents=True, exist_ok=True)
    pp.timing_json.write_text(json.dumps(timing, indent=2), encoding="utf-8")
    total = sum(timing.values())
    print(f"tts: {made} generated, {skipped} reused. total narration {total:.1f}s")
    print(f"timing written: {pp.timing_json}")
    return 0


def _load_timing(pp: paths.ProjectPaths) -> dict[str, float]:
    if not pp.timing_json.exists():
        raise SystemExit(f"missing {pp.timing_json}  (run `tts --slug {pp.slug}` first)")
    return json.loads(pp.timing_json.read_text(encoding="utf-8"))


def cmd_kenburns(args: argparse.Namespace) -> int:
    """Render a clip per segment, each lasting its narration's duration.

    A present ``heroes/<id>.mp4`` overrides the still and is normalized to match;
    otherwise the segment's ``scenes/<id>.png`` gets the Ken Burns treatment.
    """
    pp, cfg, segments = _load_project(args.slug)
    timing = _load_timing(pp)
    pp.clips.mkdir(parents=True, exist_ok=True)

    made = heroes = skipped = missing = 0
    for index, seg in enumerate(segments):
        if seg.id not in timing:
            print(f"  skip {seg.id}: no audio duration (run tts)")
            missing += 1
            continue
        clip = pp.clip_mp4(seg.id)
        if clip.exists() and not args.force:
            skipped += 1
            continue
        if pp.has_hero_clip(seg.id):
            kenburns.render_hero_clip(
                pp.hero_clip(seg.id),
                clip,
                duration_s=timing[seg.id],
                fps=cfg.fps,
                size=cfg.size,
            )
            heroes += 1
        elif pp.has_scene_image(seg.id):
            kenburns.render_clip(
                pp.scene_image(seg.id),
                clip,
                duration_s=timing[seg.id],
                fps=cfg.fps,
                size=cfg.size,
                motion_name=seg.motion or cfg.default_motion,
                max_zoom=cfg.max_zoom,
                index=index,
            )
            made += 1
        else:
            print(f"  skip {seg.id}: no scenes/{seg.id}.* image or heroes/{seg.id}.mp4")
            missing += 1
    print(f"kenburns: {made} stills, {heroes} hero clips, {skipped} reused, {missing} skipped.")
    return 0


def _build_narration(pp: paths.ProjectPaths, segments: list) -> Path:
    """Concat per-segment wavs (in order) into build/narration.wav and return it."""
    wavs = [pp.audio_wav(s.id) for s in segments if pp.audio_wav(s.id).exists()]
    if not wavs:
        raise SystemExit(f"no audio found; run `tts --slug {pp.slug}` first")
    return assemble.concat(wavs, pp.build / "narration.wav", list_name="_audio.txt")


def cmd_captions(args: argparse.Namespace) -> int:
    """Generate build/captions.srt using the configured engine."""
    pp, cfg, segments = _load_project(args.slug)
    if cfg.caption_engine == "none":
        print("caption_engine = none; skipping captions")
        return 0
    timing = _load_timing(pp)
    audio = pp.build / "narration.wav"
    if cfg.caption_engine == "whisper" and not audio.exists():
        audio = _build_narration(pp, segments)
    srt = captions.generate(
        cfg.caption_engine,
        segments=segments,
        timing=timing,
        audio_path=audio,
        out_srt=pp.captions_srt,
    )
    print(f"captions ({cfg.caption_engine}) -> {srt}")
    return 0


def cmd_assemble(args: argparse.Namespace) -> int:
    """Concat clips + narration into the final video, burning captions + ducking music."""
    pp, cfg, segments = _load_project(args.slug)
    pp.build.mkdir(parents=True, exist_ok=True)

    # Only segments that have BOTH a rendered clip and narration audio, in script order,
    # so video and audio sets stay aligned (the R2 sync invariant).
    usable = [s for s in segments if pp.clip_mp4(s.id).exists() and pp.audio_wav(s.id).exists()]
    if not usable:
        raise SystemExit("nothing to assemble: no segments have both a clip and audio")
    if len(usable) < len(segments):
        absent = ", ".join(s.id for s in segments if s not in usable)
        print(f"warning: assembling {len(usable)}/{len(segments)} segments; missing: {absent}")

    clips = [pp.clip_mp4(s.id) for s in usable]
    wavs = [pp.audio_wav(s.id) for s in usable]
    silent = assemble.concat(clips, pp.build / "video_silent.mp4", list_name="_clips.txt")
    narration = assemble.concat(wavs, pp.build / "narration.wav", list_name="_audio.txt")

    srt = pp.captions_srt if (cfg.caption_engine != "none" and pp.captions_srt.exists()) else None
    music = None
    if cfg.music:
        candidate = pp.root / cfg.music
        if candidate.exists():
            music = candidate
        else:
            print(f"warning: music {candidate} not found; skipping music bed")

    out = assemble.finalize(
        silent,
        narration,
        pp.final_video,
        srt=srt,
        music=music,
        music_gain_db=cfg.music_gain_db,
    )
    extras = []
    if srt:
        extras.append("captions")
    if music:
        extras.append("music")
    suffix = f" (+{', '.join(extras)})" if extras else ""
    print(f"assembled: {out}  ({ffmpeg.ffprobe_duration(out):.1f}s){suffix}")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    """One-command chain: tts -> kenburns -> captions -> assemble.

    Fails loudly (before any work) if any segment lacks a scene image or hero clip.
    Each step is idempotent; pass --force to rebuild existing outputs.
    """
    pp, _cfg, segments = _load_project(args.slug)
    missing = [s.id for s in segments if not (pp.has_scene_image(s.id) or pp.has_hero_clip(s.id))]
    if missing:
        print(f"cannot build - {len(missing)}/{len(segments)} segments missing a visual:")
        print("  " + ", ".join(missing))
        print("Generate scenes/<id>.png (or heroes/<id>.mp4), then re-run. See `status`.")
        return 1

    ns = argparse.Namespace(slug=args.slug, force=args.force)
    for name, step in (
        ("tts", cmd_tts),
        ("kenburns", cmd_kenburns),
        ("captions", cmd_captions),
        ("assemble", cmd_assemble),
    ):
        print(f"\n=== build: {name} ===")
        rc = step(ns)
        if rc:
            return rc
    print(f"\nbuild complete -> {pp.final_video}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cpipe", description="Cartoon-history video pipeline")
    parser.add_argument("--version", action="version", version=f"cpipe {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doctor = sub.add_parser("doctor", help="verify the environment")
    p_doctor.set_defaults(func=cmd_doctor)

    p_demo = sub.add_parser("demo", help="render a 2-clip Ken Burns smoke video")
    p_demo.add_argument("--out", default="demo.mp4", help="output path (default: demo.mp4)")
    p_demo.add_argument("--fps", type=int, default=30)
    p_demo.add_argument("--size", default="1280x720", help="WxH (default: 1280x720)")
    p_demo.add_argument("--duration", type=float, default=2.0, help="seconds per clip")
    p_demo.set_defaults(func=cmd_demo)

    p_new = sub.add_parser("new", help="scaffold a new project")
    p_new.add_argument("--slug", required=True, help="project folder name, e.g. boredom")
    p_new.add_argument("--force", action="store_true", help="write missing files if dir exists")
    p_new.set_defaults(func=cmd_new)

    p_draft = sub.add_parser("draft", help="LLM-draft script.md + PROMPTS.md for a topic")
    p_draft.add_argument("--slug", required=True)
    p_draft.add_argument("--topic", required=True, help="what the video is about")
    p_draft.add_argument("--force", action="store_true", help="overwrite an existing script.md")
    p_draft.set_defaults(func=cmd_draft)

    p_seg = sub.add_parser("segment", help="split pasted script.txt into scenes (script.md)")
    p_seg.add_argument("--slug", required=True)
    p_seg.add_argument(
        "--target-seconds", type=float, help="seconds/scene (default: project config)"
    )
    p_seg.add_argument("--target-words", type=int, help="words/scene (overrides --target-seconds)")
    p_seg.add_argument("--force", action="store_true", help="overwrite an existing script.md")
    p_seg.set_defaults(func=cmd_segment)

    p_prompts = sub.add_parser("prompts", help="LLM-generate image prompts into PROMPTS.md")
    p_prompts.add_argument("--slug", required=True)
    p_prompts.add_argument("--batch", type=int, default=20, help="scenes per LLM call")
    p_prompts.add_argument("--force", action="store_true", help="regenerate an existing PROMPTS.md")
    p_prompts.set_defaults(func=cmd_prompts)

    p_status = sub.add_parser("status", help="per-segment readiness dashboard")
    p_status.add_argument("--slug", required=True)
    p_status.set_defaults(func=cmd_status)

    p_tts = sub.add_parser("tts", help="synthesize per-segment narration + timing")
    p_tts.add_argument("--slug", required=True)
    p_tts.add_argument("--force", action="store_true", help="re-synthesize existing wavs")
    p_tts.set_defaults(func=cmd_tts)

    p_kb = sub.add_parser("kenburns", help="render a clip per segment (still or hero)")
    p_kb.add_argument("--slug", required=True)
    p_kb.add_argument("--force", action="store_true", help="re-render existing clips")
    p_kb.set_defaults(func=cmd_kenburns)

    p_cap = sub.add_parser("captions", help="generate build/captions.srt")
    p_cap.add_argument("--slug", required=True)
    p_cap.set_defaults(func=cmd_captions)

    p_asm = sub.add_parser("assemble", help="concat clips + narration into the final video")
    p_asm.add_argument("--slug", required=True)
    p_asm.set_defaults(func=cmd_assemble)

    p_build = sub.add_parser("build", help="tts -> kenburns -> captions -> assemble")
    p_build.add_argument("--slug", required=True)
    p_build.add_argument("--force", action="store_true", help="rebuild existing outputs")
    p_build.set_defaults(func=cmd_build)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
