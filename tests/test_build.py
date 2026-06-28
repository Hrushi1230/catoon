"""Tests for the build chain's validation gate and draft file output (offline)."""

from __future__ import annotations

import argparse
import json

from cpipe import cli


def test_build_fails_loudly_on_missing_visuals(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # projects/ resolves under the temp dir
    assert cli.main(["new", "--slug", "t"]) == 0

    rc = cli.cmd_build(argparse.Namespace(slug="t", force=False))
    out = capsys.readouterr().out
    assert rc == 1
    assert "cannot build" in out
    # Template has S01..S04 with no images -> all should be reported missing.
    for sid in ("S01", "S02", "S03", "S04"):
        assert sid in out


def test_build_passes_validation_when_visuals_present(tmp_path, monkeypatch, mocker):
    monkeypatch.chdir(tmp_path)
    cli.main(["new", "--slug", "t"])
    from cpipe import paths, script_parser

    pp = paths.ProjectPaths.for_slug("t")
    # Drop a placeholder image for every segment so validation passes...
    for seg in script_parser.load_segments(pp.script_md):
        (pp.scenes / f"{seg.id}.png").write_bytes(b"x")
    # ...then stop the chain at the first real step so no network/ffmpeg is needed.
    sentinel = mocker.patch("cpipe.cli.cmd_tts", return_value=0)
    mocker.patch("cpipe.cli.cmd_kenburns", return_value=0)
    mocker.patch("cpipe.cli.cmd_captions", return_value=0)
    mocker.patch("cpipe.cli.cmd_assemble", return_value=0)

    rc = cli.cmd_build(argparse.Namespace(slug="t", force=False))
    assert rc == 0
    assert sentinel.called  # got past validation into the chain


def test_draft_writes_script_and_prompts(tmp_path, monkeypatch, mocker):
    monkeypatch.chdir(tmp_path)
    cli.main(["new", "--slug", "t"])
    sample = {
        "title": "Test Q?",
        "segments": [
            {"id": "S01", "kind": "hook", "text": "one two three.", "image_prompt": "a, cartoon"},
            {"id": "S02", "kind": "payoff", "text": "four five six.", "image_prompt": "b, cartoon"},
        ],
    }
    mocker.patch("cpipe.gemini.generate_text", return_value=json.dumps(sample))

    rc = cli.cmd_draft(argparse.Namespace(slug="t", topic="boredom", force=True))
    assert rc == 0
    from cpipe import paths, script_parser

    pp = paths.ProjectPaths.for_slug("t")
    segs = script_parser.load_segments(pp.script_md)
    assert [s.id for s in segs] == ["S01", "S02"]
    assert "a, cartoon" in pp.prompts_md.read_text(encoding="utf-8")
