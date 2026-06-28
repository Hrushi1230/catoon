"""Filesystem layout for a project — single source of truth for where things live.

A project lives at ``projects/<slug>/`` with this structure (see SPEC §Project Structure):

    project.yaml  script.md  scenes/ heroes/ assets/ audio/ clips/ build/ out/

``ProjectPaths`` resolves every path by convention so the rest of the code never
hard-codes a folder name. Image/audio/clip files are mapped by segment id.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Accepted scene-image extensions (first match wins; .png is the canonical default).
IMAGE_EXTS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp")


def projects_dir() -> Path:
    """Base directory holding all projects (relative to the current working dir)."""
    return Path("projects")


def templates_dir() -> Path:
    """Repository ``templates/`` directory (sibling of the ``cpipe`` package)."""
    return Path(__file__).resolve().parent.parent / "templates"


@dataclass(frozen=True)
class ProjectPaths:
    slug: str
    root: Path

    @classmethod
    def for_slug(cls, slug: str, base: Path | str | None = None) -> ProjectPaths:
        base_dir = Path(base) if base is not None else projects_dir()
        return cls(slug=slug, root=base_dir / slug)

    # --- top-level files ---
    @property
    def project_yaml(self) -> Path:
        return self.root / "project.yaml"

    @property
    def script_md(self) -> Path:
        return self.root / "script.md"

    @property
    def script_txt(self) -> Path:
        """Raw paste target for long-form scripts (consumed by `segment`)."""
        return self.root / "script.txt"

    # --- subdirectories ---
    @property
    def scenes(self) -> Path:
        return self.root / "scenes"

    @property
    def heroes(self) -> Path:
        return self.root / "heroes"

    @property
    def assets(self) -> Path:
        return self.root / "assets"

    @property
    def audio(self) -> Path:
        return self.root / "audio"

    @property
    def clips(self) -> Path:
        return self.root / "clips"

    @property
    def build(self) -> Path:
        return self.root / "build"

    @property
    def out(self) -> Path:
        return self.root / "out"

    def subdirs(self) -> list[Path]:
        return [self.scenes, self.heroes, self.assets, self.audio, self.clips, self.build, self.out]

    # --- derived build artifacts ---
    @property
    def timing_json(self) -> Path:
        return self.build / "timing.json"

    @property
    def captions_srt(self) -> Path:
        return self.build / "captions.srt"

    @property
    def prompts_md(self) -> Path:
        return self.scenes / "PROMPTS.md"

    @property
    def final_video(self) -> Path:
        return self.out / f"{self.slug}.mp4"

    # --- per-segment file mapping (by convention) ---
    def scene_image(self, seg_id: str) -> Path:
        """Existing scene image for *seg_id* (any accepted ext), else the canonical .png path."""
        for ext in IMAGE_EXTS:
            candidate = self.scenes / f"{seg_id}{ext}"
            if candidate.exists():
                return candidate
        return self.scenes / f"{seg_id}.png"

    def has_scene_image(self, seg_id: str) -> bool:
        return any((self.scenes / f"{seg_id}{ext}").exists() for ext in IMAGE_EXTS)

    def hero_clip(self, seg_id: str) -> Path:
        return self.heroes / f"{seg_id}.mp4"

    def has_hero_clip(self, seg_id: str) -> bool:
        return self.hero_clip(seg_id).exists()

    def audio_wav(self, seg_id: str) -> Path:
        return self.audio / f"{seg_id}.wav"

    def clip_mp4(self, seg_id: str) -> Path:
        return self.clips / f"{seg_id}.mp4"
