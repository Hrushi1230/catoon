"""Unit tests for project config + path helpers."""

from __future__ import annotations

import pytest

from cpipe import config
from cpipe.paths import ProjectPaths


def test_defaults_fill_missing_fields():
    cfg = config.from_mapping({"title": "Boredom"})
    assert cfg.title == "Boredom"
    assert cfg.voice == "Charon"  # default
    assert cfg.tts_model == "gemini-2.5-flash-preview-tts"
    assert cfg.script_model == "gemini-2.5-flash"
    assert cfg.fps == 30
    assert cfg.target_seconds_per_image == 5.0
    assert cfg.caption_engine == "whisper"
    assert cfg.music is None


def test_overrides_and_size_props():
    cfg = config.from_mapping({"resolution": "1080x1920", "fps": 24, "max_zoom": 1.3})
    assert cfg.resolution == "1080x1920"
    assert cfg.width == 1080
    assert cfg.height == 1920
    assert cfg.fps == 24
    assert cfg.size == "1080x1920"


def test_resolution_normalized():
    cfg = config.from_mapping({"resolution": "1920 X 1080"})
    assert cfg.resolution == "1920x1080"


@pytest.mark.parametrize(
    "bad",
    [
        {"resolution": "1920"},
        {"resolution": "axb"},
        {"fps": 0},
        {"max_zoom": 0.5},
        {"default_motion": "spin"},
        {"caption_engine": "robot"},
        {"target_seconds_per_image": 0},
    ],
)
def test_invalid_values_raise(bad):
    with pytest.raises(config.ConfigError):
        config.from_mapping(bad)


def test_non_mapping_raises():
    with pytest.raises(config.ConfigError):
        config.from_mapping(["not", "a", "map"])  # type: ignore[arg-type]


def test_load_config_missing_file(tmp_path):
    with pytest.raises(config.ConfigError):
        config.load_config(tmp_path / "nope.yaml")


def test_load_config_roundtrip(tmp_path):
    p = tmp_path / "project.yaml"
    p.write_text("title: Smoking\nfps: 25\n", encoding="utf-8")
    cfg = config.load_config(p)
    assert cfg.title == "Smoking"
    assert cfg.fps == 25


def test_project_paths_layout(tmp_path):
    pp = ProjectPaths.for_slug("boredom", base=tmp_path)
    assert pp.project_yaml == tmp_path / "boredom" / "project.yaml"
    assert pp.audio_wav("S01") == tmp_path / "boredom" / "audio" / "S01.wav"
    assert pp.final_video == tmp_path / "boredom" / "out" / "boredom.mp4"
    assert len(pp.subdirs()) == 7


def test_scene_image_prefers_existing_ext(tmp_path):
    pp = ProjectPaths.for_slug("p", base=tmp_path)
    pp.scenes.mkdir(parents=True)
    # No file yet -> canonical .png path, not "present".
    assert not pp.has_scene_image("S01")
    assert pp.scene_image("S01").name == "S01.png"
    # A .jpg counts as present and is returned.
    (pp.scenes / "S01.jpg").write_bytes(b"x")
    assert pp.has_scene_image("S01")
    assert pp.scene_image("S01").name == "S01.jpg"
