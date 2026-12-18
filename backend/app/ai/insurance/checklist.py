from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.schemas.insurance import ChecklistItem, InsuranceClaimForm

_POLICY_PATH = Path(__file__).resolve().parent / "policy_sim.json"


@lru_cache(maxsize=1)
def load_policy_sim() -> dict:
    return json.loads(_POLICY_PATH.read_text(encoding="utf-8"))


def _is_major_damage(form: InsuranceClaimForm) -> bool:
    dmg = str(form.vehicle_damage.value or "").lower()
    return any(
        w in dmg
        for w in (
            "major",
            "total",
            "heavy",
            "engine",
            "chassis",
            "frame",
            "badly",
            "bada",
            "zyada",
            "मोठे",
        )
    )


def build_insurance_checklist(
    form: InsuranceClaimForm,
    language: str = "hinglish",
) -> tuple[str, list[ChecklistItem]]:
    """Deterministic policy-driven document checklist with localized reasons."""
    policy = load_policy_sim()
    lang = normalize_lang_code(language)
    items: list[ChecklistItem] = []

    injury = form.injury_occurred.value is True or form.hospital_treatment_mentioned.value is True
    third_party = form.third_party_involved.value is True or form.police_fir_mentioned.value is True
    major_dmg = _is_major_damage(form)
    has_vehicle_damage = bool(
        form.vehicle_damage.value
        and str(form.vehicle_damage.value).lower() not in ("none", "no", "false", "nahi")
    )

    for doc in policy.get("documents", []):
        cond = doc.get("condition")
        include = bool(doc.get("always_required"))
        if cond == "injury_occurred" and injury:
            include = True
        elif cond == "third_party_or_major_damage" and (third_party or major_dmg):
            include = True
        elif cond == "vehicle_damage" and has_vehicle_damage:
            include = True

        if include:
            items.append(
                ChecklistItem(
                    doc_code=doc["doc_code"],
                    title=get_localized_string(doc["title"], lang),
                    required=True,
                    reason=get_localized_string(doc["reason"], lang),
                    status="pending",
                )
            )

    return str(policy.get("policy_name", "Simulated Policy")), items
