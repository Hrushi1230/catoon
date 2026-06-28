"""Turn a pasted prose script into numbered scenes (pure, no I/O, no network).

The user writes/pastes a full script into ``script.txt``; this module splits it into
``[{id, kind, text}]`` segments that ``gemini.render_script_md`` writes as ``script.md``.

Auto-detect of the paste format:
- Blank-line-separated blocks   -> each block is an explicit beat (kept 1:1).
- One sentence per line (most lines end with . ! ?) -> each line is a beat.
- Otherwise continuous prose     -> sentence-split, then packed to ~target words/scene.

Pacing: ``target_words = round(seconds_per_image * wpm / 60)`` (150 wpm, 5s -> ~13 words).
"""

from __future__ import annotations

import re

DEFAULT_WPM = 150.0
_MIN_WORDS = 5  # fragments shorter than this get merged into a neighbor

# Abbreviations (lowercased, trailing dot stripped) that must NOT end a sentence.
_ABBREVS = frozenset(
    {
        "mr",
        "mrs",
        "ms",
        "dr",
        "st",
        "sr",
        "jr",
        "vs",
        "etc",
        "approx",
        "ca",
        "fig",
        "no",
        "vol",
        "cf",
        "col",
        "gen",
        "gov",
        "prof",
        "rev",
        "co",
        "inc",
        "ltd",
        "e.g",
        "i.e",
        "a.m",
        "p.m",
        "b.c",
        "a.d",
        "b.c.e",
    }
)

_SENT_END = re.compile(r"([.!?]+)(\s+)")
_CLAUSE = re.compile(r"(?<=[,;:])\s+")


def words_for_seconds(seconds: float, wpm: float = DEFAULT_WPM) -> int:
    """Words of narration that fill *seconds* at *wpm* (at least 1)."""
    return max(1, round(seconds * wpm / 60.0))


def split_sentences(text: str) -> list[str]:
    """Split a prose blob into sentences, guarding abbreviations and decimals."""
    text = " ".join(text.split())
    if not text:
        return []
    sentences: list[str] = []
    start = 0
    for m in _SENT_END.finditer(text):
        before = text[start : m.start(1)]
        prev_word = before.split()[-1].lower().rstrip(".") if before.split() else ""
        if prev_word in _ABBREVS:
            continue  # e.g. "Dr." / "e.g." — not a sentence end
        nxt = text[m.end() : m.end() + 1]
        if nxt and nxt.islower():
            continue  # lowercase after the dot -> not a real boundary
        sentences.append(text[start : m.end(1)].strip())
        start = m.end()
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return [s for s in sentences if s]


def _hard_pack(words: list[str], target: int) -> list[str]:
    out: list[str] = []
    cur: list[str] = []
    for w in words:
        cur.append(w)
        if len(cur) >= target:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def _clause_split(sentence: str, target: int, max_words: int) -> list[str]:
    """Break an over-long sentence on clause boundaries, hard-splitting as a last resort."""
    if len(sentence.split()) <= max_words:
        return [sentence]
    pieces = _CLAUSE.split(sentence)
    chunks: list[str] = []
    cur: list[str] = []
    cur_w = 0
    for p in pieces:
        pw = len(p.split())
        if cur and cur_w + pw > max_words:
            chunks.append(" ".join(cur))
            cur, cur_w = [p], pw
        else:
            cur.append(p)
            cur_w += pw
    if cur:
        chunks.append(" ".join(cur))
    result: list[str] = []
    for c in chunks:
        result.extend(_hard_pack(c.split(), target) if len(c.split()) > max_words else [c])
    return result


def _greedy_pack(atoms: list[str], target: int, max_words: int) -> list[str]:
    """Greedily merge atoms (sentences/clauses) into ~target-word segments."""
    segments: list[str] = []
    cur = ""
    cur_w = 0
    for a in atoms:
        aw = len(a.split())
        if cur and (cur_w >= target or cur_w + aw > max_words):
            segments.append(cur)
            cur, cur_w = a, aw
        else:
            cur = f"{cur} {a}".strip()
            cur_w += aw
    if cur:
        segments.append(cur)
    # Fold any stray tiny tail into the previous segment.
    if len(segments) > 1 and len(segments[-1].split()) < _MIN_WORDS:
        segments[-2] = f"{segments[-2]} {segments.pop()}"
    return segments


def detect_units(raw: str) -> tuple[list[str], bool]:
    """Return (units, explicit). *explicit* means the user marked their own beats."""
    raw = raw.strip()
    if not raw:
        return [], False
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    if len(blocks) > 1:
        return [" ".join(b.split()) for b in blocks], True
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if len(lines) > 1:
        ends = sum(1 for ln in lines if ln[-1] in ".!?")
        if ends / len(lines) >= 0.8:  # deliberate one-sentence-per-line
            return lines, True
    return [" ".join(raw.split())], False


def segment_text(raw: str, *, target_words: int) -> list[dict]:
    """Split *raw* into ``[{id, kind, text}]`` scenes packed to ~*target_words*."""
    units, explicit = detect_units(raw)
    if not units:
        return []
    max_words = max(target_words + 2, round(target_words * 1.8))

    if explicit:
        texts: list[str] = []
        for u in units:
            texts.extend(_clause_split(u, target_words, max_words))
    else:
        atoms: list[str] = []
        for sentence in split_sentences(units[0]):
            atoms.extend(_clause_split(sentence, target_words, max_words))
        texts = _greedy_pack(atoms, target_words, max_words)

    n = len(texts)
    segments: list[dict] = []
    for i, text in enumerate(texts):
        kind = "hook" if i == 0 else "payoff" if i == n - 1 else "body"
        segments.append({"id": f"S{i + 1:02d}", "kind": kind, "text": text.strip()})
    return segments
