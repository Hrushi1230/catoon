"""Unit tests for the prose->scenes segmenter (pure)."""

from __future__ import annotations

from cpipe import segmenter


def test_words_for_seconds():
    assert segmenter.words_for_seconds(5) == 12  # round(12.5) -> 12
    assert segmenter.words_for_seconds(8) == 20
    assert segmenter.words_for_seconds(0.1) == 1  # floor at 1


def test_split_sentences_basic():
    s = segmenter.split_sentences("First sentence. Second one! A third? Yes.")
    assert s == ["First sentence.", "Second one!", "A third?", "Yes."]


def test_split_sentences_guards_abbreviations_and_decimals():
    text = "Dr. Jones studied 3.5 million years. Then e.g. fire changed things. Done."
    s = segmenter.split_sentences(text)
    # "Dr.", "3.5", and "e.g." must not create boundaries.
    assert s == [
        "Dr. Jones studied 3.5 million years.",
        "Then e.g. fire changed things.",
        "Done.",
    ]


def test_prose_packs_to_target():
    raw = (
        "Boredom is ancient. Humans carved flutes from bone. "
        "They painted bison on cave walls. They told stories by firelight. "
        "They played games with pebbles. The restless brain endures."
    )
    segs = segmenter.segment_text(raw, target_words=12)
    assert len(segs) >= 3
    assert [s["id"] for s in segs] == [f"S{i + 1:02d}" for i in range(len(segs))]
    assert segs[0]["kind"] == "hook"
    assert segs[-1]["kind"] == "payoff"
    assert all(s["kind"] == "body" for s in segs[1:-1])


def test_long_sentence_is_clause_split():
    raw = (
        "Long ago, before fire was reliable, before any written word, before farming, "
        "humans still found ways to pass the empty hours of the cold dark night."
    )
    segs = segmenter.segment_text(raw, target_words=10)
    # A single 25+ word sentence should become more than one scene.
    assert len(segs) >= 2


def test_explicit_blocks_kept_one_to_one():
    raw = "First beat here.\n\nSecond beat here.\n\nThird beat here."
    segs = segmenter.segment_text(raw, target_words=12)
    assert [s["text"] for s in segs] == [
        "First beat here.",
        "Second beat here.",
        "Third beat here.",
    ]


def test_one_sentence_per_line_detected():
    raw = "What did they do?\nThey carved flutes.\nThey painted walls."
    units, explicit = segmenter.detect_units(raw)
    assert explicit is True
    assert len(units) == 3


def test_hard_wrapped_prose_treated_as_prose():
    # Lines that don't end in punctuation = wrapped prose, not beats.
    raw = "Boredom is ancient and\nhumans always found ways\nto fill the empty hours."
    units, explicit = segmenter.detect_units(raw)
    assert explicit is False
    assert len(units) == 1


def test_empty_returns_nothing():
    assert segmenter.segment_text("   \n  ", target_words=12) == []
