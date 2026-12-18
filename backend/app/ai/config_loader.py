from __future__ import annotations

import json
import logging
from pathlib import Path

from app.ai.schemas.common import SelectedConfig, TaskSelection

logger = logging.getLogger(__name__)

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "selected_config.json"

BUILTIN_DEFAULT_CONFIG = SelectedConfig(
    schema_version="1.0",
    benchmark_summary_hash="builtin-default",
    tasks={
        "asr": TaskSelection(
            preferred_when_live="S1", fallback="S1", selected_reason="Default Sarvam + postproc"
        ),
        "intent": TaskSelection(
            preferred_when_live="hybrid_rules_llm",
            fallback="rules",
            selected_reason="High-recall emergency rules + hybrid",
        ),
        "kfs": TaskSelection(
            preferred_when_live="K3",
            fallback="K1",
            selected_reason="Arithmetic cross-validated extraction",
        ),
        "explain": TaskSelection(
            preferred_when_live="E2", fallback="E1", selected_reason="Verified LLM with E1 fallback"
        ),
        "whatif": TaskSelection(
            preferred_when_live="W3", fallback="W1", selected_reason="Rules-first what-if parser"
        ),
        "teachback": TaskSelection(
            preferred_when_live="T3",
            fallback="T1",
            selected_reason="Deterministic-first teach-back grader",
        ),
        "insurance": TaskSelection(
            preferred_when_live="I4", fallback="I1", selected_reason="Bounded slot-filling loop"
        ),
        "fraud_text": TaskSelection(
            preferred_when_live="F6",
            fallback="F2",
            selected_reason="Hybrid rules + TF-IDF/LR + LLM on ambiguous",
        ),
        "fraud_screenshot": TaskSelection(
            preferred_when_live="X3", fallback="X1", selected_reason="OCR + multimodal reconciled"
        ),
        "complaint_extract": TaskSelection(
            preferred_when_live="C3", fallback="C1", selected_reason="Bounded slot-filling loop"
        ),
        "complaint_draft": TaskSelection(
            preferred_when_live="D2", fallback="D1", selected_reason="Verified LLM with D1 fallback"
        ),
        "emergency": TaskSelection(
            preferred_when_live="rules_offline",
            fallback="rules_offline",
            selected_reason="Offline rule-only emergency detection",
        ),
    },
)


def load_selected_config(path: str | Path | None = None) -> SelectedConfig:
    """Load and validate selected_config.json, falling back to safe built-in defaults."""
    target = Path(path) if path else DEFAULT_CONFIG_PATH
    if not target.exists():
        return BUILTIN_DEFAULT_CONFIG.model_copy(deep=True)
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        cfg = SelectedConfig.model_validate(raw)
        # Ensure all required tasks exist by filling missing from built-in default
        merged_tasks = dict(BUILTIN_DEFAULT_CONFIG.tasks)
        merged_tasks.update(cfg.tasks)
        cfg.tasks = merged_tasks
        return cfg
    except Exception as exc:
        logger.warning("Failed to load %s (%s); using built-in default config.", target, exc)
        return BUILTIN_DEFAULT_CONFIG.model_copy(deep=True)


def resolve_approach(
    task: str,
    config: SelectedConfig,
    *,
    is_live_provider: bool,
    override: str | None = None,
    allow_override: bool = False,
) -> tuple[str, str]:
    """Return (primary_approach, fallback_approach) for a task."""
    sel = config.tasks.get(task) or BUILTIN_DEFAULT_CONFIG.tasks[task]
    if allow_override and override:
        return override, sel.fallback
    if is_live_provider:
        return sel.preferred_when_live, sel.fallback
    return sel.fallback, sel.fallback
