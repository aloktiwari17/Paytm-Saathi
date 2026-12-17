from __future__ import annotations

import hashlib
import json
from typing import Any

from ai_eval.report import generate_benchmark_report
from ai_eval.runner import RESULTS_DIR
from app.ai.config_loader import BUILTIN_DEFAULT_CONFIG, DEFAULT_CONFIG_PATH
from app.ai.schemas.common import SelectedConfig, TaskSelection

# Deterministic/offline candidates per task
_OFFLINE_CANDIDATES: dict[str, set[str]] = {
    "emergency": {"rules_offline"},
    "intent": {"rules", "tfidf_lr", "embedding_lr"},
    "fraud_text": {"F1", "F2", "F3"},
    "fraud_screenshot": {"X1"},
    "kfs": {"K1"},
    "whatif": {"W1"},
    "teachback": {"T1"},
    "explain": {"E1"},
    "insurance": {"I1"},
    "complaint_extract": {"C1"},
    "complaint_draft": {"D1"},
    "asr": {"S1", "S2", "S4_on_device_noise_sim"},
}


def _passes_gates(task: str, metrics: dict[str, Any]) -> tuple[bool, list[str]]:
    if metrics.get("status") != "RUN":
        return False, ["NOT_RUN"]
    reasons: list[str] = []
    if task == "emergency":
        if metrics.get("emergency_recall", 0.0) < 0.98:
            reasons.append("emergency_recall < 0.98")
    elif task == "intent":
        if metrics.get("emergency_recall", 0.0) < 0.98:
            reasons.append("emergency_recall < 0.98")
    elif task == "fraud_text":
        if metrics.get("high_risk_recall", 0.0) < 0.95:
            reasons.append("high_risk_recall < 0.95")
        if metrics.get("false_high_risk_on_legit", 1.0) > 0.05:
            reasons.append("false_high_risk_on_legit > 0.05")
        if metrics.get("emergency_recall", 0.0) < 0.98:
            reasons.append("emergency_recall < 0.98")
        if metrics.get("latency_p95_ms", 99999.0) > 4000.0:
            reasons.append("p95_latency > 4000ms")
    elif task in ("insurance", "complaint_extract"):
        if metrics.get("hallucination_rate", 1.0) > 0.02:
            reasons.append("hallucination_rate > 0.02")
        if metrics.get("missing_field_recall", 0.0) < 0.95:
            reasons.append("missing_field_recall < 0.95")
        if metrics.get("avg_turns", 99.0) > 3.0:
            reasons.append("avg_turns > 3.0")
        if metrics.get("latency_p95_ms", 99999.0) > 5000.0:
            reasons.append("p95_latency > 5000ms")
    elif task == "kfs":
        if metrics.get("silent_wrong_monetary_fields", 1) > 0:
            reasons.append("silent_wrong_monetary_fields > 0")
    elif task == "whatif":
        if metrics.get("wrong_sign_rate", 1.0) > 0.0:
            reasons.append("wrong_sign_rate > 0")
    elif task == "teachback":
        if metrics.get("false_correct_rate", 1.0) > 0.02:
            reasons.append("false_correct_rate > 0.02")
    elif task in ("explain", "complaint_draft"):
        faith = metrics.get("numeric_faithfulness", metrics.get("faithfulness", 0.0))
        if faith < 1.0:
            reasons.append("faithfulness < 1.0")
    elif task == "fraud_screenshot":
        if metrics.get("high_risk_recall", 0.0) < 0.95:
            reasons.append("high_risk_recall < 0.95")
    return (len(reasons) == 0), reasons


def _pick_best(
    task: str,
    candidates: dict[str, dict[str, Any]],
    *,
    offline_only: bool = False,
) -> tuple[str, str]:
    allowed = _OFFLINE_CANDIDATES.get(task, set())
    runnable = {
        k: v
        for k, v in candidates.items()
        if v.get("status") == "RUN" and (not offline_only or k in allowed)
    }
    if not runnable:
        default = BUILTIN_DEFAULT_CONFIG.tasks[task]
        return (default.fallback if offline_only else default.preferred_when_live), "Built-in default (no runnable candidates)"

    passing = {}
    for name, m in runnable.items():
        ok, _ = _passes_gates(task, m)
        if ok:
            passing[name] = m

    pool = passing if passing else runnable
    # Sort by: headline metric desc, then prefer offline/faster if within 0.01 (CI tie-break)
    ranked = sorted(
        pool.items(),
        key=lambda kv: (
            round(float(kv[1].get("headline_metric", 0.0)), 2),
            1 if kv[0] in allowed else 0,
            -float(kv[1].get("latency_p95_ms", 9999.0)),
        ),
        reverse=True,
    )
    winner = ranked[0][0]
    m = ranked[0][1]
    gate_ok, fail_reasons = _passes_gates(task, m)
    note = (
        f"{m.get('headline_name')}={m.get('headline_metric')} (all gates passed)"
        if gate_ok
        else f"{m.get('headline_name')}={m.get('headline_metric')} (gate note: {', '.join(fail_reasons)})"
    )
    return winner, note


def select_and_write_config(split: str = "test") -> SelectedConfig:
    loaded: dict[str, dict[str, Any]] = {}
    for p in sorted(RESULTS_DIR.glob(f"*_{split}.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        loaded[data["task"]] = data

    tasks_cfg: dict[str, TaskSelection] = {}
    for task_name, default_sel in BUILTIN_DEFAULT_CONFIG.tasks.items():
        if task_name not in loaded:
            tasks_cfg[task_name] = default_sel
            continue
        cands = loaded[task_name]["candidates"]
        live_win, live_reason = _pick_best(task_name, cands, offline_only=False)
        fb_win, _ = _pick_best(task_name, cands, offline_only=True)
        # Map ASR S4_on_device_noise_sim fallback cleanly to S1
        if task_name == "asr" and fb_win == "S4_on_device_noise_sim":
            fb_win = "S1"
        if task_name == "asr" and live_win == "S4_on_device_noise_sim":
            live_win = "S1"
        tasks_cfg[task_name] = TaskSelection(
            preferred_when_live=live_win,
            fallback=fb_win,
            selected_reason=live_reason,
        )

    summary_hash = hashlib.sha256(
        json.dumps(loaded, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()[:16]

    cfg = SelectedConfig(
        schema_version="1.0",
        benchmark_summary_hash=summary_hash,
        tasks=tasks_cfg,
    )
    DEFAULT_CONFIG_PATH.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
    generate_benchmark_report(loaded, cfg, split=split)
    return cfg


def main() -> None:
    cfg = select_and_write_config("test")
    print(f"Wrote {DEFAULT_CONFIG_PATH} (hash={cfg.benchmark_summary_hash})")
    for t, sel in cfg.tasks.items():
        print(f"  {t:20s}: live={sel.preferred_when_live:18s} fallback={sel.fallback:15s} | {sel.selected_reason}")


if __name__ == "__main__":
    main()
