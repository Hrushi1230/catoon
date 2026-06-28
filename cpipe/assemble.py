"""Concatenate rendered clips and mux narration into the final video.

Uses ffmpeg's concat *demuxer* with stream copy: because every clip (and every TTS
WAV) shares identical encoder/format settings, ``-c copy`` joins them losslessly and
preserves each part's duration exactly, so total = sum of parts. Because every clip
is rendered to its own segment's audio length, concatenated-video and
concatenated-audio stay aligned through the final beat (SPEC R2). Caption burn-in and
the music bed are layered on in later tasks (T7–T9).
"""

from __future__ import annotations

from pathlib import Path

from . import ffmpeg


def write_concat_list(clips: list[Path | str], list_path: Path) -> Path:
    """Write a concat-demuxer list file referencing *clips* (absolute, posix paths)."""
    lines = [f"file '{Path(c).resolve().as_posix()}'" for c in clips]
    list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return list_path


def concat_cmd(list_path: Path | str, out: Path | str) -> list[str]:
    """Build the ffmpeg concat-demuxer command (pure)."""
    return [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_path),
        "-c",
        "copy",
        str(out),
    ]


def concat(
    clips: list[Path | str],
    out: Path | str,
    *,
    workdir: Path | None = None,
    list_name: str = "_concat.txt",
) -> Path:
    """Concatenate *clips* (video or audio) into *out* and return its path.

    The intermediate list file is written in *workdir* (or next to *out*). Pass a
    distinct *list_name* when concatenating both a video set and an audio set into the
    same directory so the two list files don't clobber each other.
    """
    if not clips:
        raise ValueError("concat() requires at least one input")
    out = Path(out)
    workdir = workdir or out.parent
    workdir.mkdir(parents=True, exist_ok=True)
    list_path = write_concat_list(clips, workdir / list_name)
    ffmpeg.run(concat_cmd(list_path, out))
    return out


# Burned-caption look: white text, black outline, bottom-centered (libass force_style).
SUB_STYLE = (
    "Fontsize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
    "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=40"
)


def finalize_cmd(
    video: Path | str,
    narration: Path | str,
    out: Path | str,
    *,
    srt_name: str | None = None,
    music: Path | str | None = None,
    music_gain_db: float = -22.0,
    crf: int = 20,
) -> list[str]:
    """Build the final-render command (pure).

    Inputs are always video (0) + narration (1), plus music (2) when given. Video is
    stream-copied unless captions must be burned (then re-encoded with the subtitles
    filter). When *music* is present it is looped, lowered by *music_gain_db*, and mixed
    under the narration (``normalize=0`` keeps the voice at full level).

    *srt_name* must be a bare filename resolved against the run's cwd (set by
    :func:`finalize`), so the filtergraph avoids Windows drive-colon escaping.
    """
    args = ["ffmpeg", "-y", "-i", str(video), "-i", str(narration)]
    if music is not None:
        args += ["-stream_loop", "-1", "-i", str(music)]

    fc: list[str] = []
    if srt_name:
        fc.append(f"[0:v]subtitles={srt_name}:force_style='{SUB_STYLE}'[v]")
        vmap = "[v]"
        vcodec = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf)]
    else:
        vmap = "0:v"
        vcodec = ["-c:v", "copy"]

    if music is not None:
        fc.append(
            f"[2:a]volume={music_gain_db}dB[m];[1:a][m]amix=inputs=2:duration=first:normalize=0[a]"
        )
        amap = "[a]"
    else:
        amap = "1:a"

    if fc:
        args += ["-filter_complex", ";".join(fc)]
    args += ["-map", vmap, "-map", amap, *vcodec, "-c:a", "aac", "-b:a", "192k"]
    args += ["-shortest", str(out)]
    return args


def finalize(
    video: Path | str,
    narration: Path | str,
    out: Path | str,
    *,
    srt: Path | str | None = None,
    music: Path | str | None = None,
    music_gain_db: float = -22.0,
    crf: int = 20,
) -> Path:
    """Render the final video: narration muxed in, captions burned, music ducked.

    Runs with cwd set to the SRT's directory so the subtitles filter can use a bare
    filename (Windows-safe). All media paths are passed absolute.
    """
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cwd: Path | None = None
    srt_name: str | None = None
    if srt is not None:
        srt = Path(srt)
        srt_name = srt.name
        cwd = srt.parent
    cmd = finalize_cmd(
        Path(video).resolve(),
        Path(narration).resolve(),
        out.resolve(),
        srt_name=srt_name,
        music=Path(music).resolve() if music is not None else None,
        music_gain_db=music_gain_db,
        crf=crf,
    )
    ffmpeg.run(cmd, cwd=cwd)
    return out
