"""Ken Burns clip rendering: build the ffmpeg command, then (optionally) run it.

``kenburns_cmd`` is pure (returns an arg list) so the exact ffmpeg invocation is
unit-testable without rendering. ``render_clip`` runs it.

Why pre-scale before zoompan: zoompan steps in integer pixels, which makes a slow
zoom on a normal-resolution still visibly jitter. Up-scaling the input first
(``scale=PRESCALE:-2``) gives sub-pixel-smooth motion; ``-2`` keeps the auto height
even. The clip's frame count is ``round(duration × fps)`` and ``-frames:v`` pins the
output to exactly that, so a clip's length equals its narration beat (see SPEC R2).
"""

from __future__ import annotations

from pathlib import Path

from . import ffmpeg, motion

DEFAULT_PRESCALE_W = 8000


def frame_count(duration_s: float, fps: int) -> int:
    """Frames for *duration_s* at *fps* (at least 1)."""
    return max(1, round(duration_s * fps))


def kenburns_cmd(
    image: Path | str,
    out: Path | str,
    *,
    duration_s: float,
    fps: int,
    size: str,
    motion_name: str,
    max_zoom: float,
    index: int = 0,
    prescale_w: int = DEFAULT_PRESCALE_W,
) -> list[str]:
    """Build the ffmpeg command that turns one still into a Ken Burns clip.

    *size* is ``"WxH"`` (e.g. ``"1920x1080"``). *motion_name* may be ``"alternate"``
    (resolved against *index*) or a concrete preset. Returns the argument list only.
    """
    resolved = motion.resolve_motion(motion_name, index)
    n = frame_count(duration_s, fps)
    z, x, y = motion.zoompan_expr(resolved, n, max_zoom)

    # Single-quote each expression so its inner commas/colons aren't read as filter
    # separators. The whole -vf value is one argv token (no shell), so the quotes
    # reach ffmpeg's filtergraph parser literally — exactly as intended.
    vf = f"scale={prescale_w}:-2,zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={size}:fps={fps}"
    return [
        "ffmpeg",
        "-y",
        "-i",
        str(image),
        "-vf",
        vf,
        "-frames:v",
        str(n),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-an",
        str(out),
    ]


def render_clip(
    image: Path | str,
    out: Path | str,
    *,
    duration_s: float,
    fps: int = 30,
    size: str = "1920x1080",
    motion_name: str = "alternate",
    max_zoom: float = 1.18,
    index: int = 0,
    prescale_w: int = DEFAULT_PRESCALE_W,
) -> Path:
    """Render a single Ken Burns clip to *out* and return its path."""
    cmd = kenburns_cmd(
        image,
        out,
        duration_s=duration_s,
        fps=fps,
        size=size,
        motion_name=motion_name,
        max_zoom=max_zoom,
        index=index,
        prescale_w=prescale_w,
    )
    ffmpeg.run(cmd)
    return Path(out)


def hero_clip_cmd(
    src: Path | str,
    out: Path | str,
    *,
    duration_s: float,
    fps: int,
    size: str,
) -> list[str]:
    """Build the command that normalizes a hero (Veo) clip to match Ken Burns clips.

    Scales/letterboxes the source to *size*, fixes fps, strips audio (narration is
    separate), and forces the clip to exactly *duration_s*: ``-t`` trims a longer clip,
    while ``tpad`` clones the final frame to extend a shorter one. The result shares the
    Ken Burns clips' codec/format so the concat demuxer can stream-copy them together.
    """
    width, height = size.split("x")
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},"
        f"tpad=stop_mode=clone:stop_duration={duration_s:.3f}"
    )
    return [
        "ffmpeg",
        "-y",
        "-i",
        str(src),
        "-vf",
        vf,
        "-t",
        f"{duration_s:.3f}",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-an",
        str(out),
    ]


def render_hero_clip(
    src: Path | str,
    out: Path | str,
    *,
    duration_s: float,
    fps: int = 30,
    size: str = "1920x1080",
) -> Path:
    """Normalize a hero clip to *duration_s* / *size* / *fps* and return its path."""
    ffmpeg.run(hero_clip_cmd(src, out, duration_s=duration_s, fps=fps, size=size))
    return Path(out)
