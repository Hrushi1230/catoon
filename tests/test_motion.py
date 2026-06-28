"""Unit tests for motion presets (pure expression math)."""

from __future__ import annotations

import pytest

from cpipe import motion


def test_resolve_alternate_cycles_by_index():
    seq = [motion.resolve_motion("alternate", i) for i in range(5)]
    assert seq == ["zoom_in", "pan_lr", "zoom_out", "pan_rl", "zoom_in"]


def test_resolve_passthrough_concrete():
    assert motion.resolve_motion("zoom_out", 3) == "zoom_out"


def test_resolve_unknown_raises():
    with pytest.raises(ValueError):
        motion.resolve_motion("spin", 0)


def test_zoom_in_expression_shape():
    z, x, y = motion.zoompan_expr("zoom_in", frames=60, max_zoom=1.18)
    assert z.startswith("min(zoom+")
    assert z.endswith(",1.18)")
    assert x == "iw/2-(iw/zoom/2)"
    assert y == "ih/2-(ih/zoom/2)"


def test_zoom_out_starts_high():
    z, _, _ = motion.zoompan_expr("zoom_out", frames=60, max_zoom=1.2)
    assert z.startswith("if(lte(zoom,1.0),1.2,")
    assert "max(zoom-" in z


def test_pan_lr_constant_zoom_and_linear_x():
    z, x, _ = motion.zoompan_expr("pan_lr", frames=50, max_zoom=1.15)
    assert z == "1.15"
    assert x == "(iw-iw/zoom)*on/49"


def test_pan_rl_reverses():
    _, x, _ = motion.zoompan_expr("pan_rl", frames=50, max_zoom=1.15)
    assert x == "(iw-iw/zoom)*(1-on/49)"


def test_single_frame_is_static():
    z, x, y = motion.zoompan_expr("zoom_in", frames=1, max_zoom=1.3)
    assert z == "1"


def test_zoom_step_reaches_ceiling_over_duration():
    # Accumulating `step` once per frame should reach (or just exceed) max_zoom.
    frames, mz = 90, 1.18
    z, _, _ = motion.zoompan_expr("zoom_in", frames, mz)
    step = float(z.split("zoom+")[1].split(",")[0])
    assert step * frames == pytest.approx(mz - 1.0, abs=1e-6)
