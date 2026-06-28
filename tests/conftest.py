"""Shared pytest fixtures/helpers."""

from __future__ import annotations

import pytest

from cpipe import ffmpeg

ffmpeg_required = pytest.mark.skipif(
    not (ffmpeg.have("ffmpeg") and ffmpeg.have("ffprobe")),
    reason="ffmpeg/ffprobe not on PATH",
)
