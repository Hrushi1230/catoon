"""Thin, testable wrapper around the ffmpeg/ffprobe binaries.

Design rules (see SPEC §Code Style / Boundaries):
- Commands are run from an argument list, never via the shell (Windows-path safe).
- Command *builders* live elsewhere and stay pure; this module only runs them
  and parses ffprobe output.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    """Raised when an ffmpeg/ffprobe invocation exits non-zero."""


def have(tool: str) -> bool:
    """Return True if *tool* (e.g. ``"ffmpeg"``) is resolvable on PATH."""
    return shutil.which(tool) is not None


def run(
    args: list[str], *, check: bool = True, cwd: Path | str | None = None
) -> subprocess.CompletedProcess[str]:
    """Run *args* (an ffmpeg/ffprobe command) without a shell and capture output.

    *cwd* sets the working directory — used so the ``subtitles`` filter can reference
    an SRT by bare filename, avoiding Windows drive-colon escaping in the filtergraph.
    Raises :class:`FFmpegError` on a non-zero exit when *check* is True.
    """
    proc = subprocess.run(args, capture_output=True, text=True, cwd=cwd)
    if check and proc.returncode != 0:
        raise FFmpegError(
            f"command failed (exit {proc.returncode}): {' '.join(args)}\n"
            f"--- stderr ---\n{proc.stderr.strip()}"
        )
    return proc


def ffprobe_duration(path: Path | str) -> float:
    """Return the duration of a media file in seconds, via ffprobe."""
    args = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    out = run(args).stdout.strip()
    if not out:
        raise FFmpegError(f"ffprobe returned no duration for {path}")
    return float(out)


def make_test_image(path: Path, *, pattern: str = "testsrc2", size: str = "1280x720") -> Path:
    """Generate a single synthetic image via ffmpeg's lavfi source (for demos/tests).

    *pattern* is any lavfi video source, e.g. ``testsrc2`` or ``smptebars``.
    """
    args = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"{pattern}=size={size}",
        "-frames:v",
        "1",
        str(path),
    ]
    run(args)
    return path
