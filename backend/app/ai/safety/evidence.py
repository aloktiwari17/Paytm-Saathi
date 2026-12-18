from __future__ import annotations

import re

from rapidfuzz import fuzz

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _norm(text: str) -> str:
    cleaned = text.translate(DEVANAGARI_DIGITS).lower()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _boundary_substring(ev: str, src: str) -> bool:
    """Return True if ev appears in src without splitting an ASCII/alphanumeric word."""
    start = 0
    while True:
        idx = src.find(ev, start)
        if idx == -1:
            return False
        left_ok = idx == 0 or not (
            ev[0].isascii()
            and ev[0].isalnum()
            and src[idx - 1].isascii()
            and src[idx - 1].isalnum()
        )
        end = idx + len(ev)
        right_ok = end == len(src) or not (
            ev[-1].isascii() and ev[-1].isalnum() and src[end].isascii() and src[end].isalnum()
        )
        if left_ok and right_ok:
            return True
        start = idx + 1


def verify_evidence_span(
    evidence: str | None,
    source_text: str,
    *,
    fuzzy_threshold: float = 90.0,
    asr_normalized_text: str | None = None,
) -> bool:
    """Verify that an extracted evidence span really appears in the source utterance.

    Rejects fabricated/prefixed evidence (e.g. 'at accident hua' when source is 'kal raat accident hua').
    """
    if not evidence or not source_text:
        return False
    ev = _norm(evidence)
    if len(ev) < 2:
        return False
    candidates = [_norm(source_text)]
    if asr_normalized_text:
        candidates.append(_norm(asr_normalized_text))

    for src in candidates:
        if _boundary_substring(ev, src):
            return True

    # Near-exact fallback (punctuation/minor ASR spelling diff only; every token must align)
    ev_tokens = [t for t in re.findall(r"[a-z0-9\u0900-\u097f]+", ev) if len(t) >= 2]
    if not ev_tokens:
        return False
    for src in candidates:
        src_tokens = re.findall(r"[a-z0-9\u0900-\u097f]+", src)
        if not src_tokens:
            continue
        if fuzz.partial_ratio(ev, src) < fuzzy_threshold:
            continue
        # Every token in evidence must closely match a real token in source (prevents invented prefixes like 'at ')
        all_tokens_grounded = all(
            any(t == st or fuzz.ratio(t, st) >= 85.0 for st in src_tokens) for t in ev_tokens
        )
        if all_tokens_grounded:
            return True
    return False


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
