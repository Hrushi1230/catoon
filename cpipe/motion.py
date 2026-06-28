"""Ken Burns motion presets — pure expression builders for the ffmpeg ``zoompan`` filter.

These functions never touch ffmpeg; they return the ``z`` (zoom), ``x`` and ``y``
expression strings that the caller embeds in a ``zoompan`` filter. Keeping them pure
makes the motion math unit-testable without rendering anything.

Coordinate model (zoompan): for each output frame it crops a region of size
``iw/zoom × ih/zoom`` at top-left ``(x, y)`` from the (pre-scaled) input, then scales
that crop to the output size. So a centered view is ``x = iw/2 - iw/zoom/2``, and a
left→right pan moves ``x`` from ``0`` to ``iw - iw/zoom``. zoompan clamps x/y to valid
bounds, so mild overshoot at the final frame is harmless.
"""

from __future__ import annotations

PRESETS: tuple[str, ...] = ("zoom_in", "zoom_out", "pan_lr", "pan_rl", "still")

# Cycle used when the project/default motion is "alternate".
_ALTERNATION: tuple[str, ...] = ("zoom_in", "pan_lr", "zoom_out", "pan_rl")

_X_CENTER = "iw/2-(iw/zoom/2)"
_Y_CENTER = "ih/2-(ih/zoom/2)"


def resolve_motion(name: str, index: int) -> str:
    """Resolve a (possibly ``"alternate"``) motion name to a concrete preset.

    ``"alternate"`` cycles through a varied sequence keyed by the clip *index* so
    consecutive clips don't all move the same way.
    """
    if name == "alternate":
        return _ALTERNATION[index % len(_ALTERNATION)]
    if name not in PRESETS:
        raise ValueError(f"unknown motion {name!r}; expected one of {PRESETS} or 'alternate'")
    return name


def zoompan_expr(motion: str, frames: int, max_zoom: float) -> tuple[str, str, str]:
    """Return ``(z, x, y)`` expression strings for a concrete motion preset.

    *frames* is the clip length in frames; *max_zoom* the peak zoom factor (e.g. 1.18).
    The caller is responsible for wrapping each expression in single quotes inside the
    filter string (so the inner commas are not parsed as filter separators).
    """
    if motion not in PRESETS:
        raise ValueError(f"zoompan_expr expects a concrete preset, got {motion!r}")

    # Too short to animate meaningfully — hold a static centered frame.
    if frames <= 1 or motion == "still":
        return "1", _X_CENTER, _Y_CENTER

    mz = round(float(max_zoom), 4)
    step = (mz - 1.0) / frames
    den = frames - 1  # linear interpolation denominator for pans

    if motion == "zoom_in":
        # Accumulate zoom each frame up to the ceiling (canonical, battle-tested form).
        return f"min(zoom+{step:.6f},{mz})", _X_CENTER, _Y_CENTER

    if motion == "zoom_out":
        # On the first frame zoom<=1.0, so jump to max; then decay back toward 1.0.
        return f"if(lte(zoom,1.0),{mz},max(zoom-{step:.6f},1.0))", _X_CENTER, _Y_CENTER

    if motion == "pan_lr":
        # Constant zoom, slide the crop window left→right.
        return f"{mz}", f"(iw-iw/zoom)*on/{den}", _Y_CENTER

    # pan_rl: right→left.
    return f"{mz}", f"(iw-iw/zoom)*(1-on/{den})", _Y_CENTER
