from __future__ import annotations

import re

from rapidfuzz import fuzz

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _norm(text: str) -> str:
    cleaned = text.translate(DEVANAGARI_DIGITS).lower()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def verify_evidence_span(
    evidence: str | None,
    source_text: str,
    *,
    fuzzy_threshold: float = 82.0,
) -> bool:
    """Verify that an extracted evidence span really appears in the user's utterance."""
    if not evidence or not source_text:
        return False
    ev = _norm(evidence)
    src = _norm(source_text)
    if len(ev) < 2:
        return False
    if ev in src:
        return True
    return fuzz.partial_ratio(ev, src) >= fuzzy_threshold


_NUMBER_TOKEN_RE = re.compile(r"[0-9०-९]+(?:,[0-9०-९]+)*(?:\.[0-9०-९]+)?")


def extract_numeric_values(text: str) -> list[float]:
    """Extract all numeric literals from text (Roman and Devanagari digits)."""
    vals: list[float] = []
    for match in _NUMBER_TOKEN_RE.finditer(text):
        raw = match.group(0).translate(DEVANAGARI_DIGITS).replace(",", "")
        try:
            vals.append(float(raw))
        except ValueError:
            continue
    return vals


def verify_numbers_in_text(
    generated_text: str,
    allowed_numbers: set[float] | list[float],
    *,
    tolerance: float = 0.01,
    allow_small_ordinals: bool = True,
) -> tuple[bool, list[float]]:
    """Verify that every number appearing in LLM-generated text is grounded in computed facts.

    Returns (all_verified, unverified_numbers).
    """
    allowed = [float(x) for x in allowed_numbers]
    # Standard emergency/reference constants are only allowed if explicitly passed in allowed_numbers.
    unverified: list[float] = []
    for num in extract_numeric_values(generated_text):
        if allow_small_ordinals and num in {1.0, 2.0, 3.0, 4.0, 5.0}:
            # Allow numbered list indices 1-5 when present as list markers
            if re.search(rf"(?:^|\n)\s*{int(num)}[.)]\s", generated_text):
                continue
        matched = any(abs(num - a) <= max(tolerance, abs(a) * 1e-4) for a in allowed)
        if not matched:
            unverified.append(num)
    return (len(unverified) == 0, unverified)
