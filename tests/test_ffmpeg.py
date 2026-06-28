"""Unit tests for the ffmpeg wrapper — no real ffmpeg invoked (subprocess mocked)."""

from __future__ import annotations

import subprocess

import pytest

from cpipe import ffmpeg


def _completed(
    stdout: str = "", returncode: int = 0, stderr: str = ""
) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(
        args=["x"], returncode=returncode, stdout=stdout, stderr=stderr
    )


def test_run_raises_on_nonzero(mocker):
    mocker.patch("subprocess.run", return_value=_completed(returncode=1, stderr="boom"))
    with pytest.raises(ffmpeg.FFmpegError) as exc:
        ffmpeg.run(["ffmpeg", "-i", "x"])
    assert "boom" in str(exc.value)


def test_run_no_check_returns_proc(mocker):
    mocker.patch("subprocess.run", return_value=_completed(returncode=2))
    proc = ffmpeg.run(["ffprobe"], check=False)
    assert proc.returncode == 2


def test_run_never_uses_shell(mocker):
    spy = mocker.patch("subprocess.run", return_value=_completed())
    ffmpeg.run(["ffmpeg", "-version"])
    # Boundary: commands must run from an arg list, never via the shell.
    args, kwargs = spy.call_args
    assert args[0] == ["ffmpeg", "-version"]
    assert kwargs.get("shell", False) is False


def test_ffprobe_duration_parses_float(mocker):
    mocker.patch("cpipe.ffmpeg.run", return_value=_completed(stdout="4.520000\n"))
    assert ffmpeg.ffprobe_duration("x.mp4") == pytest.approx(4.52)


def test_ffprobe_duration_empty_raises(mocker):
    mocker.patch("cpipe.ffmpeg.run", return_value=_completed(stdout="  \n"))
    with pytest.raises(ffmpeg.FFmpegError):
        ffmpeg.ffprobe_duration("x.mp4")
