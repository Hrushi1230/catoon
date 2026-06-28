"""Unit tests for the Ken Burns command builder (pure — no ffmpeg run)."""

from __future__ import annotations

from pathlib import Path

from cpipe import kenburns


def _vf(cmd: list[str]) -> str:
    return cmd[cmd.index("-vf") + 1]


def test_frame_count_rounds():
    assert kenburns.frame_count(4.0, 30) == 120
    assert kenburns.frame_count(0.51, 30) == 15  # round(15.3)
    assert kenburns.frame_count(0.0, 30) == 1  # floor of 1


def test_cmd_basic_shape():
    cmd = kenburns.kenburns_cmd(
        Path("a.png"),
        Path("o.mp4"),
        duration_s=4.0,
        fps=30,
        size="1920x1080",
        motion_name="zoom_in",
        max_zoom=1.18,
    )
    assert cmd[0] == "ffmpeg"
    assert cmd[-1] == "o.mp4"
    assert "-an" in cmd  # silent at this stage
    assert cmd[cmd.index("-frames:v") + 1] == "120"
    assert cmd[cmd.index("-pix_fmt") + 1] == "yuv420p"


def test_cmd_filter_contents():
    cmd = kenburns.kenburns_cmd(
        Path("a.png"),
        Path("o.mp4"),
        duration_s=2.0,
        fps=25,
        size="1280x720",
        motion_name="zoom_in",
        max_zoom=1.2,
    )
    vf = _vf(cmd)
    assert vf.startswith("scale=8000:-2,zoompan=")
    assert "z='min(zoom+" in vf  # expression single-quoted to protect inner comma
    assert "s=1280x720" in vf
    assert "fps=25" in vf
    assert "d=50" in vf  # 2.0s * 25fps


def test_cmd_resolves_alternate_via_index():
    # index 1 in the alternation is a left-right pan -> constant zoom, on-based x.
    cmd = kenburns.kenburns_cmd(
        Path("a.png"),
        Path("o.mp4"),
        duration_s=2.0,
        fps=30,
        size="1920x1080",
        motion_name="alternate",
        max_zoom=1.15,
        index=1,
    )
    vf = _vf(cmd)
    assert "x='(iw-iw/zoom)*on/" in vf


def test_prescale_override():
    cmd = kenburns.kenburns_cmd(
        Path("a.png"),
        Path("o.mp4"),
        duration_s=1.0,
        fps=30,
        size="640x360",
        motion_name="still",
        max_zoom=1.1,
        prescale_w=1280,
    )
    assert _vf(cmd).startswith("scale=1280:-2,")


def test_hero_clip_cmd_normalizes_and_fits_duration():
    cmd = kenburns.hero_clip_cmd(
        Path("h.mp4"), Path("o.mp4"), duration_s=5.5, fps=30, size="1920x1080"
    )
    vf = _vf(cmd)
    assert "scale=1920:1080:force_original_aspect_ratio=decrease" in vf
    assert "pad=1920:1080" in vf
    assert "fps=30" in vf
    # tpad clones the last frame to extend a short clip; -t trims a long one.
    assert "tpad=stop_mode=clone:stop_duration=5.500" in vf
    assert cmd[cmd.index("-t") + 1] == "5.500"
    assert "-an" in cmd  # narration is muxed separately
    assert cmd[cmd.index("-c:v") + 1] == "libx264"
