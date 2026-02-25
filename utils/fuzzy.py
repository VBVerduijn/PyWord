"""
Fuzzy matching utilities for sentence comparison.
Handles partial credit, word-order leniency, and error highlighting.
"""
import re
from collections import Counter
from difflib import SequenceMatcher


def _normalize(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace, normalize unicode."""
    text = text.lower().strip()
    # Normalize unicode (ij → ij, ü → u for tolerance, etc.) – keep originals for display
    text = re.sub(r"[.,!?;:\"'()/-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _words(text: str) -> list[str]:
    return _normalize(text).split()


def _token_sort_ratio(a: str, b: str) -> float:
    """Compare two strings after sorting their words (word-order insensitive)."""
    a_sorted = " ".join(sorted(_words(a)))
    b_sorted = " ".join(sorted(_words(b)))
    return SequenceMatcher(None, a_sorted, b_sorted).ratio()


def _word_overlap(a: str, b: str) -> float:
    """Fraction of words from `b` (expected) that appear in `a` (given)."""
    a_counts = Counter(_words(a))
    b_words = _words(b)
    if not b_words:
        return 1.0
    matches = 0
    for w in b_words:
        if a_counts.get(w, 0) > 0:
            matches += 1
            a_counts[w] -= 1
    return matches / len(b_words)


def match_sentence(given: str, expected: str) -> dict:
    """
    Compare a given answer to the expected answer.
    Returns a dict with:
      - score  (0.0 – 1.0)
      - result ('correct' | 'almost' | 'partial' | 'wrong')
      - feedback (human-readable string)
    """
    if not given.strip():
        return {"score": 0.0, "result": "wrong", "feedback": "Geen antwoord gegeven."}

    # Exact match after normalisation
    if _normalize(given) == _normalize(expected):
        return {"score": 1.0, "result": "correct", "feedback": "Perfect! ✓"}

    seq_ratio   = SequenceMatcher(None, _normalize(given), _normalize(expected)).ratio()
    sort_ratio  = _token_sort_ratio(given, expected)
    overlap     = _word_overlap(given, expected)

    # Use the best signal
    best = max(seq_ratio, sort_ratio, overlap)

    # Build word-level diff for feedback (Counter-based to handle duplicates)
    given_counts    = Counter(_words(given))
    expected_counts = Counter(_words(expected))

    missing_counts = expected_counts - given_counts
    extra_counts   = given_counts - expected_counts
    missing = list(missing_counts.elements())
    extra   = list(extra_counts.elements())

    feedback_parts = []
    if missing:
        feedback_parts.append(f"Ontbrekende woorden: {', '.join(missing)}")
    if extra:
        feedback_parts.append(f"Onverwachte woorden: {', '.join(extra)}")

    if best >= 0.92:
        feedback = "Bijna goed! Kleine fout(en): " + "; ".join(feedback_parts) if feedback_parts else "Bijna perfect!"
        return {"score": best, "result": "almost", "feedback": feedback}
    elif best >= 0.65:
        feedback = "Gedeeltelijk correct. " + "; ".join(feedback_parts)
        return {"score": best, "result": "partial", "feedback": feedback}
    else:
        feedback = "Niet correct. " + "; ".join(feedback_parts) if feedback_parts else "Niet correct."
        return {"score": best, "result": "wrong", "feedback": feedback}


def match_word(given: str, expected: str) -> bool:
    """
    Case-insensitive word match. `expected` may contain slash-separated
    alternatives (e.g. 'het huis / de woning').
    """
    given_norm = _normalize(given)
    alternatives = [_normalize(a) for a in re.split(r"[/|]", expected)]
    return given_norm in alternatives


# ── Shared helpers (used by both CLI and web) ────────────────────────────────

_ARTICLES = {"de ", "het ", "der ", "die ", "das ", "den ", "dem "}


def strip_article(word: str) -> str:
    """Remove German/Dutch articles for lenient word comparison."""
    lower = word.lower()
    for art in _ARTICLES:
        if lower.startswith(art):
            return word[len(art):]
    return word


def check_word(answer: str, expected: str) -> str:
    """Return 'correct', 'almost', or 'wrong'."""
    if match_word(answer, expected):
        return "correct"
    # Strip articles from each alternative independently so that
    # e.g. "het kaartje / de kaart" → "kaartje / kaart"
    stripped_given = strip_article(answer)
    alternatives = [a.strip() for a in re.split(r"[/|]", expected)]
    stripped_expected = " / ".join(strip_article(a) for a in alternatives)
    if stripped_expected and match_word(stripped_given, stripped_expected):
        return "almost"
    return "wrong"


def direction_label(d: str) -> str:
    """Human-readable label for a direction code."""
    return {"de_to_nl": "Duits \u2192 Nederlands",
            "nl_to_de": "Nederlands \u2192 Duits",
            "random":   "Willekeurig"}.get(d, d)
