"""Unit tests for script drafting (LLM call mocked; parsing/rendering are pure)."""

from __future__ import annotations

import json

import pytest

from cpipe import gemini
from cpipe.script_parser import parse_script

SAMPLE = {
    "title": "How Did Ancient Humans Kill Boredom?",
    "segments": [
        {
            "id": "S01",
            "kind": "hook",
            "text": "What did bored cavemen do?",
            "image_prompt": "a cave, cartoon",
        },
        {
            "id": "S02",
            "kind": "body",
            "text": "They carved bone flutes.",
            "image_prompt": "a flute, cartoon",
        },
        {
            "id": "S03",
            "kind": "payoff",
            "text": "Same restless brain as yours.",
            "image_prompt": "a brain, cartoon",
        },
    ],
}


def test_build_draft_prompt_mentions_topic_and_rules():
    p = gemini.build_draft_prompt("smoking in antiquity", "cartoon style", target_per_min=12)
    assert "smoking in antiquity" in p
    assert "cartoon style" in p
    assert "[UNVERIFIED]" in p
    assert "JSON" in p


def test_parse_draft_json_plain():
    data = gemini._parse_draft_json(json.dumps(SAMPLE))
    assert data["title"].startswith("How Did")
    assert len(data["segments"]) == 3


def test_parse_draft_json_strips_code_fences():
    raw = "```json\n" + json.dumps(SAMPLE) + "\n```"
    data = gemini._parse_draft_json(raw)
    assert len(data["segments"]) == 3


def test_parse_draft_json_extracts_from_prose():
    raw = "Sure! Here is your script:\n" + json.dumps(SAMPLE) + "\nHope it helps."
    data = gemini._parse_draft_json(raw)
    assert data["segments"][0]["id"] == "S01"


@pytest.mark.parametrize(
    "raw",
    ['{"title": "x"}', '{"segments": []}', "not json at all", '{"segments": [{"id": "S01"}]}'],
)
def test_parse_draft_json_invalid_raises(raw):
    with pytest.raises(gemini.GeminiError):
        gemini._parse_draft_json(raw)


def test_render_script_md_is_parseable():
    md = gemini.render_script_md(SAMPLE["title"], SAMPLE["segments"])
    segs = parse_script(md)  # round-trips through the real parser
    assert [s.id for s in segs] == ["S01", "S02", "S03"]
    assert segs[0].kind == "hook"
    assert segs[1].text == "They carved bone flutes."


def test_render_prompts_md_lists_each_segment():
    md = gemini.render_prompts_md(SAMPLE["title"], SAMPLE["segments"])
    assert "## S01" in md and "## S03" in md
    assert "a flute, cartoon" in md


def test_draft_script_dispatches(mocker):
    spy = mocker.patch("cpipe.gemini.generate_text", return_value=json.dumps(SAMPLE))
    data = gemini.draft_script("boredom", style_prompt="cartoon", model="gemini-2.5-flash")
    assert spy.called
    assert len(data["segments"]) == 3


def test_build_image_prompts_prompt_lists_scenes_and_style():
    chunk = [{"id": "S01", "text": "a cave"}, {"id": "S02", "text": "a flute"}]
    p = gemini.build_image_prompts_prompt(chunk, "cartoon style")
    assert "S01: a cave" in p and "S02: a flute" in p
    assert "cartoon style" in p
    assert "JSON array" in p


def test_parse_image_prompts_ok():
    raw = (
        '[{"id": "S01", "image_prompt": "a, cartoon"}, {"id": "S02", "image_prompt": "b, cartoon"}]'
    )
    out = gemini._parse_image_prompts(raw)
    assert [o["id"] for o in out] == ["S01", "S02"]
    assert out[0]["image_prompt"] == "a, cartoon"


def test_parse_image_prompts_strips_fences():
    raw = '```json\n[{"id": "S01", "image_prompt": "x"}]\n```'
    assert gemini._parse_image_prompts(raw)[0]["id"] == "S01"


@pytest.mark.parametrize("raw", ["[]", "not json", '[{"id": "S01"}]'])
def test_parse_image_prompts_invalid_raises(raw):
    with pytest.raises(gemini.GeminiError):
        gemini._parse_image_prompts(raw)


def test_draft_image_prompts_dispatches(mocker):
    payload = '[{"id": "S01", "image_prompt": "a, cartoon"}]'
    mocker.patch("cpipe.gemini.generate_text", return_value=payload)
    out = gemini.draft_image_prompts([{"id": "S01", "text": "a cave"}], style_prompt="cartoon")
    assert out[0]["image_prompt"] == "a, cartoon"


def test_with_retry_retries_transient_then_succeeds(mocker):
    mocker.patch("cpipe.gemini.time.sleep")  # no real waiting
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("429 rate limit exceeded")
        return "ok"

    assert gemini._with_retry(flaky, attempts=4, base_delay=0.0) == "ok"
    assert calls["n"] == 3


def test_with_retry_reraises_non_transient(mocker):
    mocker.patch("cpipe.gemini.time.sleep")

    def boom():
        raise ValueError("bad argument")

    with pytest.raises(ValueError):
        gemini._with_retry(boom)
