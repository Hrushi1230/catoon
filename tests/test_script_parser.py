"""Unit tests for the script.md parser."""

from __future__ import annotations

from pathlib import Path

import pytest

from cpipe import script_parser
from cpipe.script_parser import ScriptParseError, parse_script

FIXTURE = Path(__file__).parent / "fixtures" / "sample_script.md"


def test_parses_sample_fixture():
    segs = script_parser.load_segments(FIXTURE)
    assert [s.id for s in segs] == ["S01", "S02", "S03", "S04"]
    assert segs[0].kind == "hook"
    assert segs[3].kind == "payoff"
    # Preamble (H1 + comment) is ignored.
    assert "Sample Title" not in segs[0].text


def test_default_kind_is_body():
    segs = parse_script("## S01\njust some words here")
    assert segs[0].kind == "body"


def test_motion_override_parsed():
    segs = parse_script("## S03 · body {motion=pan_lr}\ntext")
    assert segs[0].motion == "pan_lr"
    assert segs[0].kind == "body"


def test_motion_without_kind():
    segs = parse_script("## S07 {motion=zoom_out}\ntext")
    assert segs[0].id == "S07"
    assert segs[0].kind == "body"
    assert segs[0].motion == "zoom_out"


def test_invalid_motion_raises():
    with pytest.raises(ScriptParseError):
        parse_script("## S01 {motion=teleport}\ntext")


def test_duplicate_id_raises():
    with pytest.raises(ScriptParseError):
        parse_script("## S01\na\n\n## S01\nb")


def test_no_segments_raises():
    with pytest.raises(ScriptParseError):
        parse_script("# just a title\nno segments here")


def test_word_count_and_estimate():
    seg = parse_script("## S01 · hook\none two three four five six")[0]
    assert seg.word_count == 6
    # 6 words at 150 wpm = 2.5 words/sec -> 2.4s
    assert seg.estimated_seconds() == pytest.approx(2.4, abs=0.01)


def test_multiline_body_joined_and_trimmed():
    segs = parse_script("## S01 · body\n\nline one\nline two\n\n## S02\nx")
    assert segs[0].text == "line one\nline two"
    assert segs[0].id == "S01"
