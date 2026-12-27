from __future__ import annotations

import hashlib
import json
from typing import Any

from ai_eval.hard_runner import RESULTS_DIR
from ai_eval.report import generate_benchmark_report
from app.ai.config_loader import BUILTIN_DEFAULT_CONFIG, DEFAULT_CONFIG_PATH
from app.ai.schemas.common import SelectedConfig, TaskSelection

# Deterministic / offline candidates per task
_OFFLINE_CANDIDATES: dict[str, set[str]] = {
    "emergency": {"rules_offline"},
    "intent": {"rules", "tfidf_lr", "tfidf_svd_lr", "multilingual_embed_lr"},
    "fraud_text": {"F1", "F2", "F3_tfidf_svd_lr", "F3_multilingual_embed_lr", "F_ENSEMBLE"},
    "fraud_screenshot": {"X1"},
    "kfs": {"K1"},
    "whatif": {"W1"},
    "teachback": {"T1"},
    "explain": {"E1"},
    "insurance": {"I1"},
    "complaint_extract": {"C1"},
    "complaint_draft": {"D1"},
    "asr": {"S1", "S2"},
}

# Preferred live-generalizing architecture when a live provider key is configured at runtime
_LIVE_PREFERRED_ARCH: dict[str, str] = {
    "emergency": "rules_offline",
    "intent": "hybrid_rules_llm",
    "fraud_text": "F6",
    "fraud_screenshot": "X3",
    "kfs": "K3",
    "whatif": "W3",
    "teachback": "T3",
    "explain": "E2",
    "insurance": "I4",
    "complaint_extract": "C3",
    "complaint_draft": "D2",
    "asr": "S1",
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
        if metrics.get("false_high_risk_on_legit", 1.0) > 0.03:
            reasons.append("false_high_risk_on_legit > 0.03")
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
        if metrics.get("high_risk_recall", 0.0) < 0.90:
            reasons.append("high_risk_recall < 0.90")
    return (len(reasons) == 0), reasons


def _pick_best_offline(
    task: str,
    task_data: dict[str, Any],
) -> tuple[str, str]:
    candidates = task_data.get("candidates", {})
    paired_diffs = task_data.get("paired_bootstrap_diffs", {})
    allowed = _OFFLINE_CANDIDATES.get(task, set())
    runnable = {k: v for k, v in candidates.items() if v.get("status") == "RUN" and k in allowed}
    if not runnable:
        default = BUILTIN_DEFAULT_CONFIG.tasks[task]
        return default.fallback, "Built-in default (no runnable offline candidates)"

    passing = {k: v for k, v in runnable.items() if _passes_gates(task, v)[0]}
    pool = passing if passing else runnable

    # Keep the public F_ENSEMBLE alias when tied with its identical F2 implementation.
    ranked = sorted(
        pool.items(),
        key=lambda kv: (
            round(float(kv[1].get("headline_metric", 0.0)), 4),
            1 if kv[0] == "F_ENSEMBLE" else 0,
            -float(kv[1].get("latency_p95_ms", 9999.0)),
        ),
        reverse=True,
    )
    winner, wm = ranked[0]

    # Paired bootstrap tie-break: if runner-up is NOT significantly worse (95% diff CI spans 0)
    # and is meaningfully faster (>2x faster p95), prefer the faster offline model.
    if len(ranked) > 1:
        for cand_name, cm in ranked[1:]:
            diff_key = f"{winner}_minus_{cand_name}"
            diff_info = paired_diffs.get(diff_key)
            if (
                diff_info
                and not diff_info.get("significant", True)
                and float(cm.get("latency_p95_ms", 9999.0)) * 2.0
                < float(wm.get("latency_p95_ms", 9999.0))
            ):
                winner, wm = cand_name, cm
                break

    gate_ok, fail_reasons = _passes_gates(task, wm)
    note = (
        f"hard_set {wm.get('headline_name')}={wm.get('headline_metric')} "
        f"CI={wm.get('ci_95')} p95={wm.get('latency_p95_ms')}ms (all gates passed)"
        if gate_ok
        else f"hard_set {wm.get('headline_name')}={wm.get('headline_metric')} (gate note: {', '.join(fail_reasons)})"
    )
    return winner, note


def select_and_write_config(split: str = "hard") -> SelectedConfig:
    loaded: dict[str, dict[str, Any]] = {}
    for p in sorted(RESULTS_DIR.glob(f"*_{split}.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        loaded[data["task"]] = data

    tasks_cfg: dict[str, TaskSelection] = {}
    for task_name, default_sel in BUILTIN_DEFAULT_CONFIG.tasks.items():
        if task_name not in loaded:
            tasks_cfg[task_name] = default_sel
            continue
        task_data = loaded[task_name]
        cands = task_data["candidates"]
        fb_win, fb_reason = _pick_best_offline(task_name, task_data)
        live_arch = _LIVE_PREFERRED_ARCH.get(task_name, default_sel.preferred_when_live)
        live_eval_key = "S1_live_sarvam" if task_name == "asr" else live_arch
        live_status = cands.get(live_eval_key, {}).get("status", "NOT_RUN")
        sel_reason = f"Offline fallback `{fb_win}` ({fb_reason}). Live candidate `{live_arch}` {live_status}."
        if task_name == "asr" and split == "hard":
            sel_reason += " Offline metrics measure simulated text cleanup only."
        if task_name == "fraud_text" and fb_win == "F_ENSEMBLE":
            sel_reason += " F_ENSEMBLE is the public alias for F2."
        tasks_cfg[task_name] = TaskSelection(
            preferred_when_live=live_arch,
            fallback=fb_win,
            benchmarked=(live_status == "RUN"),
            selected_reason=sel_reason,
        )

    summary_hash = hashlib.sha256(
        json.dumps(loaded, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()[:16]

    cfg = SelectedConfig(
        schema_version="2.0",
        benchmark_summary_hash=summary_hash,
        tasks=tasks_cfg,
    )
    DEFAULT_CONFIG_PATH.write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
    generate_benchmark_report(loaded, cfg, split=split)
    return cfg


def main() -> None:
    cfg = select_and_write_config("hard")
    print(f"Wrote {DEFAULT_CONFIG_PATH} (hash={cfg.benchmark_summary_hash})")
    for t, sel in cfg.tasks.items():
        print(
            f"  {t:20s}: live={sel.preferred_when_live:18s} fallback={sel.fallback:20s} | {sel.selected_reason}"
        )


if __name__ == "__main__":
    main()
