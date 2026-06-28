"""Unit tests for Gemini TTS — the network call is mocked, so these stay offline."""

from __future__ import annotations

import wave

import pytest

from cpipe import gemini


def _silence_pcm(seconds: float = 0.2) -> bytes:
    # 16-bit mono @ 24kHz -> 2 bytes/sample.
    return b"\x00\x00" * int(gemini.PCM_RATE * seconds)


def test_pcm_to_wav_writes_valid_wav(tmp_path):
    pcm = _silence_pcm(0.5)
    out = gemini.pcm_to_wav(pcm, tmp_path / "a.wav")
    assert out.exists()
    with wave.open(str(out), "rb") as w:
        assert w.getnchannels() == gemini.PCM_CHANNELS
        assert w.getsampwidth() == gemini.PCM_SAMPLE_WIDTH
        assert w.getframerate() == gemini.PCM_RATE
        assert w.getnframes() == gemini.PCM_RATE // 2  # 0.5s


def test_synthesize_segment_calls_api_and_writes(mocker, tmp_path):
    spy = mocker.patch("cpipe.gemini.generate_pcm", return_value=_silence_pcm(0.3))
    out = gemini.synthesize_segment("Hello ancient world", tmp_path / "S01.wav", voice="Charon")
    assert out.exists()
    # Style direction is prepended to the narration text.
    sent_text = spy.call_args.args[0]
    assert sent_text.endswith("Hello ancient world")
    assert spy.call_args.kwargs["voice"] == "Charon"


def test_synthesize_segment_empty_audio_raises(mocker, tmp_path):
    mocker.patch("cpipe.gemini.generate_pcm", return_value=b"")
    with pytest.raises(gemini.GeminiError):
        gemini.synthesize_segment("x", tmp_path / "x.wav", voice="Kore")


def test_load_api_key_missing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # Neutralize any .env on disk so the test is deterministic.
    monkeypatch.setattr(gemini, "load_api_key", gemini.load_api_key)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)
    with pytest.raises(gemini.GeminiError):
        gemini.load_api_key()
