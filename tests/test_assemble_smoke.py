"""Integration smoke test for Checkpoint A: images + durations -> one silent video.

Runs real ffmpeg on tiny synthetic inputs. Auto-skipped if ffmpeg/ffprobe are absent.
This is the empirical gate for the FFmpeg correctness risks (R1 jitter, total duration).
"""

from __future__ import annotations

import pytest

from cpipe import assemble, ffmpeg, kenburns

ffmpeg_required = pytest.mark.skipif(
    not (ffmpeg.have("ffmpeg") and ffmpeg.have("ffprobe")),
    reason="ffmpeg/ffprobe not on PATH",
)


@ffmpeg_required
def test_two_clips_concat_duration(tmp_path):
    size = "320x180"
    fps = 30
    dur = 0.5  # -> 15 frames each
    clips = []
    for i, pattern in enumerate(("testsrc2", "smptebars")):
        img = ffmpeg.make_test_image(tmp_path / f"img_{i}.png", pattern=pattern, size=size)
        clip = kenburns.render_clip(
            img,
            tmp_path / f"clip_{i}.mp4",
            duration_s=dur,
            fps=fps,
            size=size,
            motion_name="alternate",
            index=i,
            prescale_w=1280,  # small prescale keeps the test fast
        )
        assert clip.exists()
        # Each clip is the requested length (within a frame).
        assert ffmpeg.ffprobe_duration(clip) == pytest.approx(dur, abs=1.5 / fps)
        clips.append(clip)

    out = assemble.concat(clips, tmp_path / "out.mp4")
    assert out.exists()
    total = ffmpeg.ffprobe_duration(out)
    # Total duration == sum of parts (the R2 sync invariant in skeleton form).
    assert total == pytest.approx(len(clips) * dur, abs=0.15)
