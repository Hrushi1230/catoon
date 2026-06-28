"""Gemini API integration — per-segment text-to-speech (T6).

The network call (:func:`generate_pcm`) is isolated from the WAV-writing logic so
tests can mock it and stay offline. Gemini TTS returns *raw PCM* (16-bit, 24 kHz,
mono); we wrap it in a WAV container ourselves.

Verified against google-genai 2.10.0:
    client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=text,
        config=GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=SpeechConfig(voice_config=VoiceConfig(
                prebuilt_voice_config=PrebuiltVoiceConfig(voice_name="Charon"))),
        ),
    )
    pcm = resp.candidates[0].content.parts[0].inline_data.data
"""

from __future__ import annotations

import json
import os
import re
import time
import wave
from collections.abc import Callable
from pathlib import Path

DEFAULT_TTS_MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_SCRIPT_MODEL = "gemini-2.5-flash"

# Substrings that mark a transient error worth retrying (rate limits / 5xx).
_RETRYABLE = ("429", "rate", "resource_exhausted", "unavailable", "503", "500", "internal")
# Natural-language delivery direction prepended to each segment (the TTS models honor
# style instructions in the prompt). One consistent voice + style == channel brand.
DEFAULT_STYLE = "Read aloud in a calm, warm, authoritative documentary narrator voice"

# Raw PCM format Gemini TTS returns (used to build the WAV header).
PCM_RATE = 24000
PCM_SAMPLE_WIDTH = 2  # 16-bit
PCM_CHANNELS = 1


class GeminiError(RuntimeError):
    """Raised on missing credentials or a malformed TTS response."""


def load_api_key() -> str:
    """Return GEMINI_API_KEY. The project .env is authoritative (override=True) so a
    stale value left in the shell environment can't mask it."""
    try:
        from dotenv import load_dotenv

        load_dotenv(override=True)
    except ImportError:
        pass
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise GeminiError("GEMINI_API_KEY not set (put it in .env or the environment)")
    return key


def _client(api_key: str | None = None):
    from google import genai

    return genai.Client(api_key=api_key or load_api_key())


def _with_retry(fn: Callable[[], object], *, attempts: int = 4, base_delay: float = 2.0):
    """Call *fn*, retrying transient (rate-limit/5xx) failures with exponential backoff.

    Useful for long runs (~140 TTS calls for a 12-min video) that brush free-tier limits.
    Non-transient errors propagate immediately.
    """
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - we re-raise non-transient below
            if not any(k in str(exc).lower() for k in _RETRYABLE):
                raise
            last = exc
            if i < attempts - 1:
                time.sleep(base_delay * (2**i))
    raise GeminiError(f"gave up after {attempts} attempts: {last}")


def generate_pcm(
    text: str,
    *,
    voice: str,
    model: str = DEFAULT_TTS_MODEL,
    api_key: str | None = None,
) -> bytes:
    """Call Gemini TTS and return raw PCM bytes. **Performs a network request.**"""
    from google.genai import types

    client = _client(api_key)
    resp = _with_retry(
        lambda: client.models.generate_content(
            model=model,
            contents=text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                    )
                ),
            ),
        )
    )
    try:
        return resp.candidates[0].content.parts[0].inline_data.data
    except (AttributeError, IndexError, TypeError) as exc:
        raise GeminiError(f"no audio data in TTS response: {exc}") from exc


def pcm_to_wav(
    pcm: bytes,
    out: Path | str,
    *,
    rate: int = PCM_RATE,
    sample_width: int = PCM_SAMPLE_WIDTH,
    channels: int = PCM_CHANNELS,
) -> Path:
    """Wrap raw PCM bytes in a WAV container at *out*."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(sample_width)
        wav.setframerate(rate)
        wav.writeframes(pcm)
    return out


def synthesize_segment(
    text: str,
    out_wav: Path | str,
    *,
    voice: str,
    model: str = DEFAULT_TTS_MODEL,
    style: str | None = DEFAULT_STYLE,
    api_key: str | None = None,
) -> Path:
    """Synthesize one narration beat to a WAV file and return its path."""
    prompt = f"{style}: {text}" if style else text
    pcm = generate_pcm(prompt, voice=voice, model=model, api_key=api_key)
    if not pcm:
        raise GeminiError("TTS returned empty audio")
    return pcm_to_wav(pcm, out_wav)


# --------------------------------------------------------------------------- #
# Script drafting (T10)
# --------------------------------------------------------------------------- #


def build_draft_prompt(topic: str, style_prompt: str, target_per_min: int = 12) -> str:
    """Build the instruction for the LLM to draft a segmented script (pure)."""
    return (
        "You are a scriptwriter for a faceless YouTube 'ancient humans' history channel.\n"
        f"Write a tight, engaging narration script about: {topic}\n\n"
        "STRUCTURE:\n"
        "- Open with a curiosity-gap hook (a question + a teaser of the surprising answer).\n"
        "- Then 4-8 vivid body beats, each one concrete fact or scene, present tense.\n"
        "- End with a payoff beat tying it back to the viewer's life.\n\n"
        "RULES:\n"
        f"- One sentence per segment (~10-18 words); aim near {target_per_min} images/min.\n"
        "- Conversational, confident, second-person ('you'). No markdown inside text.\n"
        "- Mark any factual claim you are not fully sure of with a trailing [UNVERIFIED].\n"
        "- For each segment also write an image_prompt for an AI image of that beat,\n"
        f"  always ending with this style: {style_prompt}\n\n"
        "OUTPUT: Return ONLY JSON of this exact shape (no prose, no code fences):\n"
        "{\n"
        '  "title": "A short curiosity-gap question title",\n'
        '  "segments": [\n'
        '    {"id": "S01", "kind": "hook", "text": "...", "image_prompt": "..."},\n'
        '    {"id": "S02", "kind": "body", "text": "...", "image_prompt": "..."}\n'
        "  ]\n"
        "}\n"
        "Ids are S01, S02, ... in order. kind is one of hook|body|payoff|outro."
    )


def _parse_draft_json(raw: str) -> dict:
    """Parse the model's JSON reply tolerantly (strips code fences / surrounding prose)."""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    else:
        # Fall back to the outermost { ... } span.
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1:
            text = text[start : end + 1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiError(f"could not parse draft JSON: {exc}") from exc

    if not isinstance(data, dict) or "segments" not in data:
        raise GeminiError("draft JSON missing 'segments'")
    segments = data["segments"]
    if not isinstance(segments, list) or not segments:
        raise GeminiError("draft JSON 'segments' must be a non-empty list")
    for seg in segments:
        if not all(k in seg for k in ("id", "kind", "text")):
            raise GeminiError(f"draft segment missing id/kind/text: {seg}")
    data.setdefault("title", "Untitled")
    return data


def generate_text(prompt: str, *, model: str, api_key: str | None = None) -> str:
    """Call a Gemini text model and return the response text. **Network request.**"""
    from google.genai import types

    client = _client(api_key)
    resp = _with_retry(
        lambda: client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    )
    return resp.text or ""


def draft_script(
    topic: str,
    *,
    style_prompt: str,
    model: str = DEFAULT_SCRIPT_MODEL,
    target_per_min: int = 12,
    api_key: str | None = None,
) -> dict:
    """Draft a segmented script for *topic*. Returns {title, segments:[...]}."""
    prompt = build_draft_prompt(topic, style_prompt, target_per_min)
    raw = generate_text(prompt, model=model, api_key=api_key)
    return _parse_draft_json(raw)


def render_script_md(title: str, segments: list[dict]) -> str:
    """Render draft segments into script.md text (parseable by script_parser)."""
    lines = [f"# {title}", ""]
    for seg in segments:
        lines.append(f"## {seg['id']} · {seg.get('kind', 'body')}")
        lines.append(seg["text"].strip())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_prompts_md(title: str, segments: list[dict]) -> str:
    """Render per-segment image prompts into PROMPTS.md text."""
    lines = [f"# Image prompts — {title}", ""]
    for seg in segments:
        lines.append(f"## {seg['id']}")
        lines.append(seg.get("image_prompt", "").strip() or "(no prompt)")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# --------------------------------------------------------------------------- #
# Per-scene image-prompt generation (for pasted long-form scripts, T-segment)
# --------------------------------------------------------------------------- #


def build_image_prompts_prompt(segments_chunk: list[dict], style_prompt: str) -> str:
    """Build the instruction to write one image prompt per scene (pure)."""
    listing = "\n".join(f"{s['id']}: {s['text']}" for s in segments_chunk)
    return (
        "You write image-generation prompts for an AI cartoon history video.\n"
        "For EACH scene below, write one vivid image prompt depicting that moment.\n"
        f"Every prompt MUST end with this exact style: {style_prompt}\n"
        "Keep the same recurring characters/setting consistent across scenes.\n\n"
        f"SCENES:\n{listing}\n\n"
        "OUTPUT: Return ONLY a JSON array (no prose, no code fences):\n"
        '[{"id": "S01", "image_prompt": "..."}, {"id": "S02", "image_prompt": "..."}]\n'
        "Include exactly one object per scene id above."
    )


def _parse_image_prompts(raw: str) -> list[dict]:
    """Parse the model's JSON array of {id, image_prompt} tolerantly."""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    else:
        start, end = text.find("["), text.rfind("]")
        if start != -1 and end != -1:
            text = text[start : end + 1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiError(f"could not parse image-prompts JSON: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise GeminiError("image-prompts JSON must be a non-empty array")
    out: list[dict] = []
    for item in data:
        if not isinstance(item, dict) or "id" not in item or "image_prompt" not in item:
            raise GeminiError(f"image-prompt item missing id/image_prompt: {item}")
        out.append({"id": item["id"], "image_prompt": item["image_prompt"]})
    return out


def draft_image_prompts(
    segments_chunk: list[dict],
    *,
    style_prompt: str,
    model: str = DEFAULT_SCRIPT_MODEL,
    api_key: str | None = None,
) -> list[dict]:
    """Generate one image prompt per scene for a chunk of segments (network)."""
    prompt = build_image_prompts_prompt(segments_chunk, style_prompt)
    raw = generate_text(prompt, model=model, api_key=api_key)
    return _parse_image_prompts(raw)
