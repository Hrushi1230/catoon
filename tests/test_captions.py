"""Unit tests for caption generation (pure paths; whisper engine mocked)."""

from __future__ import annotations

import pytest

from cpipe import captions
from cpipe.captions import Cue
from cpipe.script_parser import parse_script


def test_format_timestamp():
    assert captions.format_timestamp(0) == "00:00:00,000"
    assert captions.format_timestamp(5.891) == "00:00:05,891"
    assert captions.format_timestamp(3661.5) == "01:01:01,500"
    assert captions.format_timestamp(-3) == "00:00:00,000"


def test_to_srt_structure():
    srt = captions.to_srt([Cue(0.0, 1.5, "hello"), Cue(1.5, 3.0, "world")])
    lines = srt.splitlines()
    assert lines[0] == "1"
    assert lines[1] == "00:00:00,000 --> 00:00:01,500"
    assert lines[2] == "hello"
    assert "2" in srt and "world" in srt


def test_segment_cues_cumulative_and_skips_missing():
    segs = parse_script("## S01\nfirst beat\n\n## S02\nsecond beat\n\n## S03\nthird beat")
    timing = {"S01": 2.0, "S03": 1.0}  # S02 has no timing -> skipped
    cues = captions.segment_cues(segs, timing)
    assert len(cues) == 2
    assert cues[0].start == 0.0 and cues[0].end == 2.0
    # S03 starts after S01's 2.0s (S02 contributes nothing).
    assert cues[1].start == 2.0 and cues[1].end == 3.0
    assert cues[0].text == "first beat"


def test_generate_none_returns_none(tmp_path):
    out = captions.generate(
        "none", segments=[], timing={}, audio_path=tmp_path / "a.wav", out_srt=tmp_path / "c.srt"
    )
    assert out is None
    assert not (tmp_path / "c.srt").exists()


def test_generate_segment_writes_srt(tmp_path):
    segs = parse_script("## S01\nhello there friend")
    out = captions.generate(
        "segment",
        segments=segs,
        timing={"S01": 2.0},
        audio_path=tmp_path / "a.wav",
        out_srt=tmp_path / "c.srt",
    )
    assert out and out.exists()
    assert "hello there friend" in out.read_text(encoding="utf-8")


def test_generate_whisper_dispatches(mocker, tmp_path):
    spy = mocker.patch("cpipe.captions.whisper_cues", return_value=[Cue(0.0, 1.0, "hi")])
    out = captions.generate(
        "whisper",
        segments=[],
        timing={},
        audio_path=tmp_path / "narration.wav",
        out_srt=tmp_path / "c.srt",
    )
    assert spy.called
    assert out.exists()
    assert "hi" in out.read_text(encoding="utf-8")


def test_generate_unknown_engine_raises(tmp_path):
    with pytest.raises(ValueError):
        captions.generate(
            "klingon", segments=[], timing={}, audio_path=tmp_path / "a", out_srt=tmp_path / "c"
        )
