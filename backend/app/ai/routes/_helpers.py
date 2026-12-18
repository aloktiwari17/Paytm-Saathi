from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.ai.lang.datetime_norm import IST
from app.ai.safety.redact import PIIRedactingLogFilter
from app.ai.schemas.common import ResponseMeta, SelectedConfig
from app.cases.models import DemoUser
from app.core.config import Settings
from app.database.seed import DEMO_USER_ID, seed_demo_data
from app.services.ai.base import AIProvider, SpeechProvider

logger = logging.getLogger("app.ai")
if not any(isinstance(f, PIIRedactingLogFilter) for f in logger.filters):
    logger.addFilter(PIIRedactingLogFilter())

HARD_RESULTS_DIR = Path(__file__).resolve().parents[3] / "ai_eval" / "results"


def parse_ref_now(iso_str: str | None) -> datetime:
    if iso_str:
        try:
            dt = datetime.fromisoformat(iso_str)
            return dt.astimezone(IST) if dt.tzinfo else dt.replace(tzinfo=IST)
        except ValueError:
            pass
    return datetime.now(IST)


def get_persona(db: Session) -> DemoUser:
    user = db.get(DemoUser, DEMO_USER_ID)
    if user is None:
        seed_demo_data(db)
        user = db.get(DemoUser, DEMO_USER_ID)
    assert user is not None
    return user


def load_hard_set_headlines() -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    if not HARD_RESULTS_DIR.exists():
        return out
    for p in sorted(HARD_RESULTS_DIR.glob("*_hard.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            task = data.get("task")
            cands = data.get("candidates", {})
            run_cands = {k: v for k, v in cands.items() if v.get("status") == "RUN"}
            if task and run_cands:
                best_k, best_v = max(
                    run_cands.items(),
                    key=lambda kv: float(kv[1].get("headline_metric") or 0.0),
                )
                out[task] = {
                    "n_samples": data.get("n_samples", 0),
                    "best_offline_candidate": best_k,
                    "headline_name": best_v.get("headline_name"),
                    "headline_metric": best_v.get("headline_metric"),
                    "ci_95": best_v.get("ci_95"),
                    "p95_ms": best_v.get("latency_p95_ms"),
                }
        except Exception:
            continue
    return out


@dataclass
class AIRouteContext:
    ai_provider: AIProvider
    speech_provider: SpeechProvider
    settings: Settings
    selected_cfg: SelectedConfig
    allow_override: bool

    def is_live(self) -> bool:
        return not self.ai_provider.metadata().is_mock

    def meta(
        self,
        *,
        approach: str,
        language: str,
        latency_ms: float,
        degraded: bool = False,
        redactions: list[str] | None = None,
        use_speech: bool = False,
        deterministic_only: bool = False,
    ) -> ResponseMeta:
        if deterministic_only:
            return ResponseMeta(
                provider="deterministic",
                model="rules-v1",
                is_mock=False,
                approach=approach,
                degraded=degraded,
                latency_ms=round(latency_ms, 2),
                language=language,
                redactions=redactions or [],
            )
        pm = self.speech_provider.metadata() if use_speech else self.ai_provider.metadata()
        return ResponseMeta(
            provider=pm.provider_name,
            model=pm.model_name,
            is_mock=pm.is_mock,
            approach=approach,
            degraded=degraded,
            latency_ms=round(latency_ms, 2),
            language=language,
            redactions=redactions or [],
        )
