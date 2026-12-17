from __future__ import annotations

from app.ai.lang.detect import normalize_lang_code

_FALLBACK_CHAIN: dict[str, list[str]] = {
    "en": ["en", "hinglish"],
    "hi": ["hi", "hinglish", "en"],
    "mr": ["mr", "hi", "hinglish", "en"],
    "hinglish": ["hinglish", "en", "hi"],
    "romanized_mr": ["mr", "hinglish", "en"],
}


def get_localized_string(
    table: dict[str, str],
    language: str,
    **fmt_kwargs: object,
) -> str:
    """Resolve a localized template string with a deterministic fallback chain."""
    norm = normalize_lang_code(language)
    chain = _FALLBACK_CHAIN.get(norm, ["hinglish", "en"])
    template = ""
    for code in chain:
        if code in table and table[code]:
            template = table[code]
            break
    if not template and table:
        template = next(iter(table.values()))
    if fmt_kwargs:
        try:
            return template.format(**fmt_kwargs)
        except Exception:
            return template
    return template
