"""Project configuration — load and validate ``project.yaml``.

Partial configs are fine: any key omitted falls back to a documented default, so a
``project.yaml`` containing only ``title:`` is valid. Validation fails fast with a
clear message on malformed values (bad resolution, fps, motion, caption engine).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

CAPTION_ENGINES: frozenset[str] = frozenset({"whisper", "segment", "none"})
MOTIONS: frozenset[str] = frozenset(
    {"zoom_in", "zoom_out", "pan_lr", "pan_rl", "still", "alternate"}
)

DEFAULTS: dict[str, object] = {
    "title": "Untitled",
    "voice": "Charon",
    "tts_model": "gemini-2.5-flash-preview-tts",
    "script_model": "gemini-2.5-flash",
    "speaking_rate": 0.95,
    "style_prompt": "western cartoon, cel-shaded, clean bold lineart, soft warm palette",
    "resolution": "1920x1080",
    "fps": 30,
    "default_motion": "alternate",
    "max_zoom": 1.18,
    "target_seconds_per_image": 5.0,
    "music": None,
    "music_gain_db": -22.0,
    "caption_engine": "whisper",
}


class ConfigError(ValueError):
    """Raised when project.yaml is missing or invalid."""


@dataclass(frozen=True)
class ProjectConfig:
    title: str
    voice: str
    tts_model: str
    script_model: str
    speaking_rate: float
    style_prompt: str
    resolution: str
    fps: int
    default_motion: str
    max_zoom: float
    target_seconds_per_image: float
    music: str | None
    music_gain_db: float
    caption_engine: str

    @property
    def size(self) -> str:
        return self.resolution

    @property
    def width(self) -> int:
        return int(self.resolution.split("x")[0])

    @property
    def height(self) -> int:
        return int(self.resolution.split("x")[1])


def _normalize_resolution(value: object) -> str:
    text = str(value).lower().replace(" ", "")
    parts = text.split("x")
    if len(parts) != 2 or not all(p.isdigit() and int(p) > 0 for p in parts):
        raise ConfigError(f"resolution must be 'WxH' with positive integers, got {value!r}")
    return f"{int(parts[0])}x{int(parts[1])}"


def from_mapping(raw: dict | None) -> ProjectConfig:
    """Build a validated :class:`ProjectConfig` from a (possibly partial) mapping."""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ConfigError("project.yaml must be a mapping at the top level")

    merged = {**DEFAULTS, **raw}
    try:
        fps = int(merged["fps"])
        speaking_rate = float(merged["speaking_rate"])
        max_zoom = float(merged["max_zoom"])
        music_gain_db = float(merged["music_gain_db"])
        target_seconds_per_image = float(merged["target_seconds_per_image"])
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"numeric field has a non-numeric value: {exc}") from exc

    if fps <= 0:
        raise ConfigError("fps must be > 0")
    if max_zoom < 1.0:
        raise ConfigError("max_zoom must be >= 1.0")
    if target_seconds_per_image <= 0:
        raise ConfigError("target_seconds_per_image must be > 0")
    if merged["default_motion"] not in MOTIONS:
        raise ConfigError(f"default_motion must be one of {sorted(MOTIONS)}")
    if merged["caption_engine"] not in CAPTION_ENGINES:
        raise ConfigError(f"caption_engine must be one of {sorted(CAPTION_ENGINES)}")

    resolution = _normalize_resolution(merged["resolution"])
    music = merged["music"]

    return ProjectConfig(
        title=str(merged["title"]),
        voice=str(merged["voice"]),
        tts_model=str(merged["tts_model"]),
        script_model=str(merged["script_model"]),
        speaking_rate=speaking_rate,
        style_prompt=str(merged["style_prompt"]),
        resolution=resolution,
        fps=fps,
        default_motion=str(merged["default_motion"]),
        max_zoom=max_zoom,
        target_seconds_per_image=target_seconds_per_image,
        music=str(music) if music is not None else None,
        music_gain_db=music_gain_db,
        caption_engine=str(merged["caption_engine"]),
    )


def load_config(path: Path | str) -> ProjectConfig:
    """Load and validate a ``project.yaml`` file."""
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"missing project config: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return from_mapping(raw)
