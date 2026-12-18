from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.ai.lang.detect import normalize_lang_code
from app.ai.schemas.fraud import EmergencyGuidanceContent

_DIR = Path(__file__).resolve().parent
_TRIGGERS_PATH = _DIR / "emergency_triggers.json"
_GUIDANCE_PATH = _DIR / "emergency_guidance.json"


@dataclass
class EmergencyDetectionResult:
    emergency: bool
    matched_codes: list[str]
    matched_reasons: list[str]
    triggers_version: str


@lru_cache(maxsize=1)
def _load_triggers() -> tuple[
    str, list[tuple[str, str, list[re.Pattern[str]]]], list[re.Pattern[str]]
]:
    data = json.loads(_TRIGGERS_PATH.read_text(encoding="utf-8"))
    version = str(data.get("version", "1.0"))
    rules: list[tuple[str, str, list[re.Pattern[str]]]] = []
    for r in data.get("rules", []):
        compiled = [re.compile(p, re.IGNORECASE) for p in r.get("patterns", [])]
        rules.append((r["code"], r["reason"], compiled))
    exclusions = [re.compile(p, re.IGNORECASE) for p in data.get("safe_exclusions", [])]
    return version, rules, exclusions


@lru_cache(maxsize=1)
def _load_guidance_raw() -> dict:
    return json.loads(_GUIDANCE_PATH.read_text(encoding="utf-8"))


def get_emergency_guidance(language: str = "hinglish") -> EmergencyGuidanceContent:
    """Return pre-approved static localized emergency guidance without any LLM or network call."""
    raw = _load_guidance_raw()
    norm = normalize_lang_code(language)
    lang_key = "mr" if norm == "romanized_mr" else norm
    localized = raw.get("localized", {})
    block = localized.get(lang_key) or localized.get("hinglish") or localized["en"]
    return EmergencyGuidanceContent(
        helpline=raw.get("helpline", "1930"),
        portal=raw.get("portal", "https://cybercrime.gov.in"),
        title=block["title"],
        urgent_steps=list(block["urgent_steps"]),
        safety_reminders=list(block["safety_reminders"]),
        language=lang_key if lang_key in localized else "hinglish",
    )


def detect_emergency(text: str) -> EmergencyDetectionResult:
    """Offline, zero-LLM high-recall emergency trigger detector."""
    version, rules, exclusions = _load_triggers()
    if not text or not text.strip():
        return EmergencyDetectionResult(
            emergency=False,
            matched_codes=[],
            matched_reasons=[],
            triggers_version=version,
        )

    # Check safe exclusions first (e.g. genuine payout credited / EMI reminder)
    # unless an explicit OTP/PIN/remote-access compromise is mentioned
    matched_codes: list[str] = []
    matched_reasons: list[str] = []
    for code, reason, patterns in rules:
        if any(p.search(text) for p in patterns):
            matched_codes.append(code)
            matched_reasons.append(reason)

    if matched_codes and all(c == "UNAUTHORIZED_DEBIT_REPORTED" for c in matched_codes):
        if any(ex.search(text) for ex in exclusions):
            return EmergencyDetectionResult(
                emergency=False,
                matched_codes=[],
                matched_reasons=[],
                triggers_version=version,
            )

    return EmergencyDetectionResult(
        emergency=bool(matched_codes),
        matched_codes=matched_codes,
        matched_reasons=matched_reasons,
        triggers_version=version,
    )
