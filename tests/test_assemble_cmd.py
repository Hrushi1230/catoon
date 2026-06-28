"""Unit tests for concat list/command builders (pure)."""

from __future__ import annotations

import pytest

from cpipe import assemble


def test_write_concat_list_format(tmp_path):
    clips = [tmp_path / "clip_000.mp4", tmp_path / "clip_001.mp4"]
    for c in clips:
        c.write_bytes(b"x")
    list_path = assemble.write_concat_list(clips, tmp_path / "list.txt")
    lines = list_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    # Absolute, forward-slash paths wrapped in single quotes (concat-demuxer safe).
    assert lines[0].startswith("file '")
    assert lines[0].endswith("clip_000.mp4'")
    assert "\\" not in lines[0]


def test_concat_cmd_uses_demuxer_and_copy():
    cmd = assemble.concat_cmd("list.txt", "out.mp4")
    assert cmd[:6] == ["ffmpeg", "-y", "-f", "concat", "-safe", "0"]
    assert cmd[cmd.index("-c") + 1] == "copy"
    assert cmd[-1] == "out.mp4"


def test_concat_empty_raises(tmp_path):
    with pytest.raises(ValueError):
        assemble.concat([], tmp_path / "out.mp4")


def test_finalize_plain_copies_video_no_filter():
    cmd = assemble.finalize_cmd("v.mp4", "a.wav", "out.mp4")
    assert "-filter_complex" not in cmd
    assert cmd[cmd.index("-c:v") + 1] == "copy"  # no captions -> stream copy
    assert "-map" in cmd and "0:v" in cmd and "1:a" in cmd
    assert cmd[cmd.index("-c:a") + 1] == "aac"
    assert "-stream_loop" not in cmd  # no music


def test_finalize_with_captions_reencodes_and_burns():
    cmd = assemble.finalize_cmd("v.mp4", "a.wav", "out.mp4", srt_name="captions.srt")
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "subtitles=captions.srt" in fc
    assert "force_style=" in fc
    assert "[v]" in cmd  # mapped from the filtergraph
    assert cmd[cmd.index("-c:v") + 1] == "libx264"  # burning requires re-encode


def test_finalize_with_music_ducks_and_loops():
    cmd = assemble.finalize_cmd("v.mp4", "a.wav", "out.mp4", music="m.mp3", music_gain_db=-20)
    assert cmd[:3] != ["ffmpeg", "-stream_loop", "-1"]  # loop applies to the music input
    assert "-stream_loop" in cmd
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "volume=-20dB" in fc
    assert "amix=inputs=2" in fc and "normalize=0" in fc
    assert "[a]" in cmd
    # No captions here -> video still copied.
    assert cmd[cmd.index("-c:v") + 1] == "copy"


def test_finalize_with_both_captions_and_music():
    cmd = assemble.finalize_cmd("v.mp4", "a.wav", "out.mp4", srt_name="c.srt", music="m.mp3")
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "subtitles=c.srt" in fc
    assert "amix=inputs=2" in fc
    assert cmd[cmd.index("-c:v") + 1] == "libx264"


def test_finalize_runs_with_cwd_at_srt_dir(mocker, tmp_path):
    run = mocker.patch("cpipe.assemble.ffmpeg.run")
    srt = tmp_path / "build" / "captions.srt"
    srt.parent.mkdir(parents=True)
    srt.write_text("x", encoding="utf-8")
    out = assemble.finalize(tmp_path / "v.mp4", tmp_path / "a.wav", tmp_path / "out.mp4", srt=srt)
    # cwd is set to the SRT's dir so the filter can use the bare filename (Windows-safe).
    assert run.call_args.kwargs["cwd"] == srt.parent
    assert "subtitles=captions.srt" in " ".join(run.call_args.args[0])
    assert out == tmp_path / "out.mp4"


def test_finalize_no_srt_uses_no_cwd(mocker, tmp_path):
    run = mocker.patch("cpipe.assemble.ffmpeg.run")
    assemble.finalize(tmp_path / "v.mp4", tmp_path / "a.wav", tmp_path / "out.mp4")
    assert run.call_args.kwargs["cwd"] is None
