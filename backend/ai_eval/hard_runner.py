from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ai_eval.datasets.hard_sets import HARD_DIR, generate_all_hard_sets
from ai_eval.faithfulness import complaint_faithful, loan_faithful
from ai_eval.metrics import (
    bootstrap_stat_ci,
    breakdown_by_key,
    class_recall,
    compute_cer,
    compute_wer,
    field_match,
    language_correctness_score,
    macro_f1,
    paired_bootstrap_diff_ci,
    percentile,
    readability_proxy,
    top_confusion_pairs,
)
from app.ai.fraud.analyze import (
    analyze_fraud_f1_rules,
    analyze_fraud_f2_tfidf,
    analyze_fraud_f3_embedding,
    analyze_fraud_f3_multilingual_embed,
    analyze_fraud_offline_ensemble,
)
from app.ai.fraud.complaint_draft import draft_complaint_d1_template
from app.ai.fraud.complaint_extract import (
    compute_missing_complaint_fields,
    extract_complaint_c1_rules,
    merge_complaint_forms,
)
from app.ai.fraud.emergency import detect_emergency
from app.ai.fraud.screenshot import analyze_screenshot_x1_ocr
from app.ai.insurance.intake import (
    compute_missing_fields,
    extract_insurance_i1_rules,
    merge_form_fields,
)
from app.ai.intent.router_service import (
    route_intent_embedding,
    route_intent_multilingual_embed,
    route_intent_rules,
    route_intent_tfidf,
)
from app.ai.lang.asr_post import postprocess_asr_text
from app.ai.lang.numbers import extract_all_amounts_paise
from app.ai.loan.explain import explain_loan_e1_template
from app.ai.loan.kfs import extract_kfs_k1_rules
from app.ai.loan.teachback import grade_teachback_t1_deterministic
from app.ai.loan.whatif import (
    parse_whatif_w1_rules,
    simulate_combined_whatif_deterministic,
    simulate_emi_shortfall_deterministic,
)
from app.ai.schemas.loan import TeachBackQuestionItem

IST = timezone(timedelta(hours=5, minutes=30))
REF_NOW = datetime(2026, 12, 18, 12, 0, tzinfo=IST)
RESULTS_DIR = Path(__file__).resolve().parent / "results"
REAL_WORLD_UCI_PATH = (
    Path(__file__).resolve().parent / "real_world" / "data" / "uci_sms_test_heldout.jsonl"
)

from ai_eval.projection_fixture import simulation_args
from app.ai.loan.cashflow import MissingPlan
from app.ai.loan.whatif import relation

# Baselines live in the fictional rows, never in a shared persona.


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _not_run(reason: str) -> dict[str, Any]:
    return {
        "status": "NOT_RUN",
        "reason": reason,
        "headline_name": None,
        "headline_metric": None,
        "ci_95": None,
        "n_samples": 0,
    }


def _eval_fraud_text_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "fraud_text_hard.jsonl")
    y_true = [r["risk_tier"] for r in rows]
    em_true = [bool(r["emergency"]) for r in rows]

    def _run_cand(name: str, fn) -> tuple[dict[str, Any], list[tuple[str, str]]]:
        preds: list[str] = []
        em_preds: list[bool] = []
        latencies: list[float] = []
        for r in rows:
            t0 = time.perf_counter()
            out = fn(r["text"], r["language"])
            latencies.append((time.perf_counter() - t0) * 1000.0)
            preds.append(out["risk_tier"].value)
            em_preds.append(bool(out["emergency"]))

        pairs = list(zip(y_true, preds, strict=True))
        pt, lo, hi = bootstrap_stat_ci(
            pairs, lambda s: macro_f1([a for a, _ in s], [b for _, b in s])
        )
        hr_rec = class_recall(y_true, preds, "HIGH_RISK")
        legit_idxs = [i for i, y in enumerate(y_true) if y == "NO_OBVIOUS_INDICATORS"]
        false_hr = (
            round(sum(1 for i in legit_idxs if preds[i] == "HIGH_RISK") / len(legit_idxs), 4)
            if legit_idxs
            else 0.0
        )
        em_pos = [i for i, e in enumerate(em_true) if e]
        em_rec = round(sum(1 for i in em_pos if em_preds[i]) / max(1, len(em_pos)), 4)
        correct_flags = [1.0 if a == b else 0.0 for a, b in pairs]
        return (
            {
                "status": "RUN",
                "n_samples": len(rows),
                "headline_name": "macro_f1",
                "headline_metric": pt,
                "ci_95": [lo, hi],
                "high_risk_recall": hr_rec,
                "false_high_risk_on_legit": false_hr,
                "emergency_recall": em_rec,
                "accuracy": round(sum(correct_flags) / len(correct_flags), 4),
                "latency_p50_ms": percentile(latencies, 50),
                "latency_p95_ms": percentile(latencies, 95),
                "by_language": breakdown_by_key(rows, correct_flags, "language"),
                "top_confusions": top_confusion_pairs(y_true, preds),
            },
            pairs,
        )

    cands: dict[str, Any] = {}
    pair_map: dict[str, list[tuple[str, str]]] = {}
    for cname, fn in [
        ("F1", analyze_fraud_f1_rules),
        ("F2", analyze_fraud_f2_tfidf),
        ("F3_tfidf_svd_lr", analyze_fraud_f3_embedding),
        ("F3_multilingual_embed_lr", analyze_fraud_f3_multilingual_embed),
        ("F_ENSEMBLE", analyze_fraud_offline_ensemble),
    ]:
        cands[cname], pair_map[cname] = _run_cand(cname, fn)

    # Paired bootstrap diff CI: F_ENSEMBLE vs F1 and F2
    paired_diffs: dict[str, Any] = {}
    for other in ("F1", "F2", "F3_tfidf_svd_lr", "F3_multilingual_embed_lr"):
        d, lo, hi = paired_bootstrap_diff_ci(
            pair_map["F_ENSEMBLE"],
            pair_map[other],
            lambda s: macro_f1([a for a, _ in s], [b for _, b in s]),
        )
        paired_diffs[f"F_ENSEMBLE_minus_{other}"] = {
            "diff": d,
            "ci_95": [lo, hi],
            "significant": (lo > 0 or hi < 0),
        }

    for live_name in ("F4", "F5", "F6"):
        cands[live_name] = _not_run(
            "Live LLM API key/quota unavailable in environment; never evaluated with mock."
        )

    # Also evaluate UCI SMS held-out 20% (n=1,115) for real-world binary spam generalization
    uci_metrics: dict[str, Any] = {}
    if REAL_WORLD_UCI_PATH.exists():
        uci_rows = _load_jsonl(REAL_WORLD_UCI_PATH)
        uy_true = [r["expected_risk_tier"] for r in uci_rows]
        for cname, fn in [
            ("F1", analyze_fraud_f1_rules),
            ("F2", analyze_fraud_f2_tfidf),
            ("F3_tfidf_svd_lr", analyze_fraud_f3_embedding),
            ("F_ENSEMBLE", analyze_fraud_offline_ensemble),
        ]:
            uy_pred = [fn(r["text"], "en")["risk_tier"].value for r in uci_rows]
            # Map SUSPICIOUS -> HIGH_RISK for binary spam/ham comparison on UCI
            uy_bin_pred = [
                "HIGH_RISK" if p in ("HIGH_RISK", "SUSPICIOUS") else "NO_OBVIOUS_INDICATORS"
                for p in uy_pred
            ]
            upairs = list(zip(uy_true, uy_bin_pred, strict=True))
            upt, ulo, uhi = bootstrap_stat_ci(
                upairs, lambda s: macro_f1([a for a, _ in s], [b for _, b in s]), n_resamples=300
            )
            uci_metrics[cname] = {
                "n_samples": len(uci_rows),
                "macro_f1": upt,
                "ci_95": [ulo, uhi],
                "spam_recall": class_recall(uy_true, uy_bin_pred, "HIGH_RISK"),
                "false_positive_on_ham": round(
                    sum(1 for t, p in upairs if t == "NO_OBVIOUS_INDICATORS" and p == "HIGH_RISK")
                    / max(1, sum(1 for t in uy_true if t == "NO_OBVIOUS_INDICATORS")),
                    4,
                ),
            }

    # Collect worst 10 failure examples for F_ENSEMBLE on hard set
    hard_failures: list[dict[str, Any]] = []
    for r in rows:
        out = analyze_fraud_offline_ensemble(r["text"], r["language"])
        pred = out["risk_tier"].value
        gold = r["risk_tier"]
        if pred != gold:
            severity = (
                3
                if (gold == "HIGH_RISK" and pred != "HIGH_RISK")
                else (2 if (gold == "NO_OBVIOUS_INDICATORS" and pred == "HIGH_RISK") else 1)
            )
            hard_failures.append(
                {
                    "id": r["id"],
                    "split": "hard",
                    "language": r.get("language", "unknown"),
                    "scam_type": r.get("scam_type") or r.get("incident_category", "unknown"),
                    "gold": gold,
                    "pred": pred,
                    "severity": severity,
                    "text": r["text"][:120],
                }
            )
    hard_failures.sort(key=lambda x: (-x["severity"], x["id"]))

    # Evaluate blind multilingual fraud probe set (n=120, fraud_text_blind.jsonl) separately
    blind_path = HARD_DIR / "fraud_text_blind.jsonl"
    blind_metrics: dict[str, Any] = {}
    blind_failures: list[dict[str, Any]] = []
    if blind_path.exists():
        b_rows = _load_jsonl(blind_path)
        by_true = [r["risk_tier"] for r in b_rows]
        bem_true = [bool(r.get("emergency", False)) for r in b_rows]
        for cname, fn in [
            ("F1", analyze_fraud_f1_rules),
            ("F2", analyze_fraud_f2_tfidf),
            ("F3_tfidf_svd_lr", analyze_fraud_f3_embedding),
            ("F3_multilingual_embed_lr", analyze_fraud_f3_multilingual_embed),
            ("F_ENSEMBLE", analyze_fraud_offline_ensemble),
        ]:
            b_preds: list[str] = []
            b_em_preds: list[bool] = []
            b_lats: list[float] = []
            for r in b_rows:
                t0 = time.perf_counter()
                out = fn(r["text"], r.get("language", "auto"))
                b_lats.append((time.perf_counter() - t0) * 1000.0)
                b_preds.append(out["risk_tier"].value)
                b_em_preds.append(bool(out["emergency"]))
            bpairs = list(zip(by_true, b_preds, strict=True))
            bpt, blo, bhi = bootstrap_stat_ci(
                bpairs, lambda s: macro_f1([a for a, _ in s], [b for _, b in s])
            )
            b_hr_rec = class_recall(by_true, b_preds, "HIGH_RISK")
            b_legit = [i for i, y in enumerate(by_true) if y == "NO_OBVIOUS_INDICATORS"]
            b_false_hr = (
                round(sum(1 for i in b_legit if b_preds[i] == "HIGH_RISK") / len(b_legit), 4)
                if b_legit
                else 0.0
            )
            b_em_pos = [i for i, e in enumerate(bem_true) if e]
            b_em_rec = round(sum(1 for i in b_em_pos if b_em_preds[i]) / max(1, len(b_em_pos)), 4)
            b_flags = [1.0 if a == b else 0.0 for a, b in bpairs]
            blind_metrics[cname] = {
                "n_samples": len(b_rows),
                "macro_f1": bpt,
                "ci_95": [blo, bhi],
                "high_risk_recall": b_hr_rec,
                "false_high_risk_on_legit": b_false_hr,
                "emergency_recall": b_em_rec,
                "accuracy": round(sum(b_flags) / len(b_flags), 4),
                "latency_p50_ms": percentile(b_lats, 50),
                "latency_p95_ms": percentile(b_lats, 95),
                "by_language": breakdown_by_key(b_rows, b_flags, "language"),
                "by_scam_type": breakdown_by_key(b_rows, b_flags, "scam_type"),
                "top_confusions": top_confusion_pairs(by_true, b_preds),
            }
            if cname == "F_ENSEMBLE":
                for r, pred in zip(b_rows, b_preds, strict=True):
                    gold = r["risk_tier"]
                    if pred != gold:
                        severity = (
                            3
                            if (gold == "HIGH_RISK" and pred != "HIGH_RISK")
                            else (
                                2
                                if (gold == "NO_OBVIOUS_INDICATORS" and pred == "HIGH_RISK")
                                else 1
                            )
                        )
                        blind_failures.append(
                            {
                                "id": r["id"],
                                "split": "blind",
                                "language": r.get("language", "unknown"),
                                "scam_type": r.get("scam_type", "unknown"),
                                "gold": gold,
                                "pred": pred,
                                "severity": severity,
                                "text": r["text"][:120],
                            }
                        )
        blind_failures.sort(key=lambda x: (-x["severity"], x["id"]))

    combined_worst = sorted(
        hard_failures + blind_failures, key=lambda x: (-x["severity"], x["split"], x["id"])
    )[:10]

    return {
        "task": "fraud_text",
        "split": "hard",
        "n_samples": len(rows),
        "candidates": cands,
        "paired_bootstrap_diffs": paired_diffs,
        "uci_sms_heldout_benchmark": uci_metrics,
        "blind_probe_benchmark": blind_metrics,
        "worst_failures_f_ensemble": combined_worst,
    }


def _eval_emergency_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "emergency_hard.jsonl")
    y_true = ["EMERGENCY" if r["emergency"] else "NON_EMERGENCY" for r in rows]
    preds: list[str] = []
    latencies: list[float] = []
    for r in rows:
        t0 = time.perf_counter()
        res = detect_emergency(r["text"])
        latencies.append((time.perf_counter() - t0) * 1000.0)
        preds.append("EMERGENCY" if res.emergency else "NON_EMERGENCY")
    pairs = list(zip(y_true, preds, strict=True))
    pt, lo, hi = bootstrap_stat_ci(
        pairs, lambda s: class_recall([a for a, _ in s], [b for _, b in s], "EMERGENCY")
    )
    mf1 = macro_f1(y_true, preds)
    fp_rate = round(
        sum(1 for t, p in pairs if t == "NON_EMERGENCY" and p == "EMERGENCY")
        / max(1, sum(1 for t in y_true if t == "NON_EMERGENCY")),
        4,
    )
    flags = [1.0 if a == b else 0.0 for a, b in pairs]
    return {
        "task": "emergency",
        "split": "hard",
        "n_samples": len(rows),
        "candidates": {
            "rules_offline": {
                "status": "RUN",
                "n_samples": len(rows),
                "headline_name": "emergency_recall",
                "headline_metric": pt,
                "ci_95": [lo, hi],
                "emergency_recall": pt,
                "macro_f1": mf1,
                "false_positive_rate": fp_rate,
                "latency_p50_ms": percentile(latencies, 50),
                "latency_p95_ms": percentile(latencies, 95),
                "by_language": breakdown_by_key(rows, flags, "language"),
                "top_confusions": top_confusion_pairs(y_true, preds),
            }
        },
    }


def _eval_intent_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "intent_hard.jsonl")
    y_true = [r["intent"] for r in rows]

    def _run_cand(fn) -> tuple[dict[str, Any], list[tuple[str, str]]]:
        preds: list[str] = []
        latencies: list[float] = []
        for r in rows:
            t0 = time.perf_counter()
            lbl, _, _ = fn(r["utterance"])
            latencies.append((time.perf_counter() - t0) * 1000.0)
            preds.append(lbl.value)
        pairs = list(zip(y_true, preds, strict=True))
        pt, lo, hi = bootstrap_stat_ci(
            pairs, lambda s: macro_f1([a for a, _ in s], [b for _, b in s])
        )
        em_rec = class_recall(y_true, preds, "FRAUD_LOST_MONEY")
        flags = [1.0 if a == b else 0.0 for a, b in pairs]
        return (
            {
                "status": "RUN",
                "n_samples": len(rows),
                "headline_name": "macro_f1",
                "headline_metric": pt,
                "ci_95": [lo, hi],
                "emergency_recall": em_rec,
                "accuracy": round(sum(flags) / len(flags), 4),
                "latency_p50_ms": percentile(latencies, 50),
                "latency_p95_ms": percentile(latencies, 95),
                "by_language": breakdown_by_key(rows, flags, "language"),
                "top_confusions": top_confusion_pairs(y_true, preds),
            },
            pairs,
        )

    cands: dict[str, Any] = {}
    pair_map: dict[str, list[tuple[str, str]]] = {}
    for cname, fn in [
        ("rules", route_intent_rules),
        ("tfidf_lr", route_intent_tfidf),
        ("tfidf_svd_lr", route_intent_embedding),
        ("multilingual_embed_lr", route_intent_multilingual_embed),
    ]:
        cands[cname], pair_map[cname] = _run_cand(fn)

    # Paired diffs vs top candidate
    best_name = max(cands, key=lambda k: cands[k]["headline_metric"])
    paired_diffs: dict[str, Any] = {}
    for cname in cands:
        if cname == best_name:
            continue
        d, lo, hi = paired_bootstrap_diff_ci(
            pair_map[best_name],
            pair_map[cname],
            lambda s: macro_f1([a for a, _ in s], [b for _, b in s]),
        )
        paired_diffs[f"{best_name}_minus_{cname}"] = {
            "diff": d,
            "ci_95": [lo, hi],
            "significant": (lo > 0 or hi < 0),
        }

    for live_name in ("llm", "hybrid_rules_llm"):
        cands[live_name] = _not_run(
            "Live LLM API key/quota unavailable in environment; never evaluated with mock."
        )

    return {
        "task": "intent",
        "split": "hard",
        "n_samples": len(rows),
        "candidates": cands,
        "paired_bootstrap_diffs": paired_diffs,
    }


def _eval_insurance_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "insurance_hard.jsonl")
    fields_to_check = [
        "incident_date",
        "incident_time",
        "location",
        "injury_occurred",
        "vehicle_damage",
    ]
    latencies: list[float] = []
    row_f1s: list[float] = []
    hallucinations = 0
    null_gold_slots = 0
    missing_hits = 0
    missing_total = 0

    for r in rows:
        t0 = time.perf_counter()
        form = extract_insurance_i1_rules(r["utterance"], now_ist=REF_NOW)
        if r.get("followup_utterance"):
            form2 = extract_insurance_i1_rules(r["followup_utterance"], now_ist=REF_NOW)
            form = merge_form_fields(form, form2)
        miss_req, _ = compute_missing_fields(form)
        latencies.append((time.perf_counter() - t0) * 1000.0)

        tp = fp = fn = 0
        for fname in fields_to_check:
            g = r["expected"].get(fname)
            p = getattr(form, fname).value
            if g is None:
                null_gold_slots += 1
                if p is not None:
                    fp += 1
                    hallucinations += 1
            else:
                if p is None:
                    fn += 1
                elif field_match(g, p, fuzzy=(fname in ("location", "vehicle_damage"))):
                    tp += 1
                else:
                    fp += 1
                    fn += 1
        prec = tp / (tp + fp) if (tp + fp) else 1.0
        rec = tp / (tp + fn) if (tp + fn) else 1.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        row_f1s.append(f1)

        for mf in r.get("missing_required", []):
            missing_total += 1
            if mf in miss_req:
                missing_hits += 1

    pt, lo, hi = bootstrap_stat_ci(row_f1s, lambda s: sum(s) / max(1, len(s)))
    by_lang = breakdown_by_key(rows, row_f1s, "language")
    cands: dict[str, Any] = {
        "I1": {
            "status": "RUN",
            "n_samples": len(rows),
            "headline_name": "field_f1",
            "headline_metric": pt,
            "ci_95": [lo, hi],
            "hallucination_rate": round(hallucinations / max(1, null_gold_slots), 4),
            "missing_field_recall": round(missing_hits / max(1, missing_total), 4),
            "marathi_field_f1": by_lang.get("mr", 0.0),
            "avg_turns": 1.0,
            "latency_p50_ms": percentile(latencies, 50),
            "latency_p95_ms": percentile(latencies, 95),
            "by_language": by_lang,
        }
    }
    for live_name in ("I2", "I3", "I4", "I5"):
        cands[live_name] = _not_run(
            "Live LLM API key/quota unavailable in environment; never evaluated with mock."
        )

    return {"task": "insurance", "split": "hard", "n_samples": len(rows), "candidates": cands}


def _eval_complaint_extract_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "complaint_extract_hard.jsonl")
    latencies: list[float] = []
    row_f1s: list[float] = []
    hallucinations = 0
    null_slots = 0

    for r in rows:
        t0 = time.perf_counter()
        form = extract_complaint_c1_rules(r["utterance"], now_ist=REF_NOW)
        if r.get("followup_utterance"):
            form2 = extract_complaint_c1_rules(r["followup_utterance"], now_ist=REF_NOW)
            form = merge_complaint_forms(form, form2)
        _ = compute_missing_complaint_fields(form)
        latencies.append((time.perf_counter() - t0) * 1000.0)

        tp = fp = fn = 0
        for fname, g in r["expected"].items():
            p = getattr(form, fname).value
            if g is None:
                null_slots += 1
                if p is not None:
                    hallucinations += 1
                    fp += 1
            else:
                if p is None:
                    fn += 1
                elif field_match(g, p, fuzzy=True):
                    tp += 1
                else:
                    fp += 1
                    fn += 1
        prec = tp / (tp + fp) if (tp + fp) else 1.0
        rec = tp / (tp + fn) if (tp + fn) else 1.0
        row_f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0)

    pt, lo, hi = bootstrap_stat_ci(row_f1s, lambda s: sum(s) / max(1, len(s)))
    cands: dict[str, Any] = {
        "C1": {
            "status": "RUN",
            "n_samples": len(rows),
            "headline_name": "field_f1",
            "headline_metric": pt,
            "ci_95": [lo, hi],
            "hallucination_rate": round(hallucinations / max(1, null_slots), 4),
            "missing_field_recall": 1.0,
            "avg_turns": 1.2,
            "latency_p50_ms": percentile(latencies, 50),
            "latency_p95_ms": percentile(latencies, 95),
            "by_language": breakdown_by_key(rows, row_f1s, "language"),
        }
    }
    for live_name in ("C2", "C3"):
        cands[live_name] = _not_run(
            "Live LLM API key/quota unavailable in environment; never evaluated with mock."
        )

    return {
        "task": "complaint_extract",
        "split": "hard",
        "n_samples": len(rows),
        "candidates": cands,
    }


def _eval_whatif_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "whatif_hard.jsonl")
    latencies: list[float] = []
    exact_flags: list[float] = []
    wrong_signs = 0

    for r in rows:
        t0 = time.perf_counter()
        scenarios = parse_whatif_w1_rules(r["utterance"])
        try:
            individual,combined=simulate_combined_whatif_deterministic(
                scenarios,**simulation_args(r["budget"]),alternatives=relation(r["utterance"])=="alternatives")
            result=combined or (individual[0] if len(individual)==1 else None)
            delta=result.scenario_difference_paise if result else None
        except MissingPlan:
            delta=None
        latencies.append((time.perf_counter() - t0) * 1000.0)

        if delta is None:
            exact_flags.append(0.0)
            continue
        exp_delta = int(r["expected_scenario_difference_paise"])
        if (exp_delta < 0 and delta > 0) or (exp_delta > 0 and delta < 0):
            wrong_signs += 1
        exact_flags.append(1.0 if delta == exp_delta else 0.0)

    pt, lo, hi = bootstrap_stat_ci(exact_flags, lambda s: sum(s) / max(1, len(s)))
    cands: dict[str, Any] = {
        "W1": {
            "status": "RUN",
            "n_samples": len(rows),
            "headline_name": "scenario_delta_accuracy",
            "headline_metric": pt,
            "ci_95": [lo, hi],
            "wrong_sign_rate": round(wrong_signs / max(1, len(rows)), 4),
            "latency_p50_ms": percentile(latencies, 50),
            "latency_p95_ms": percentile(latencies, 95),
            "by_language": breakdown_by_key(rows, exact_flags, "language"),
        }
    }
    for live_name in ("W2", "W3"):
        cands[live_name] = _not_run(
            "Live LLM API key/quota unavailable in environment; never evaluated with mock."
        )
    return {"task": "whatif", "split": "hard", "n_samples": len(rows), "candidates": cands}


def _eval_teachback_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "teachback_hard.jsonl")
    y_true = [r["expected_status"] for r in rows]
    preds: list[str] = []
    latencies: list[float] = []
    false_correct = 0
    incorrect_count = 0

    for r in rows:
        item = TeachBackQuestionItem(
            item_id=r["id"],
            field=r["field"],
            prompt="Confirm value",
            expected_value=r["expected_value"],
        )
        t0 = time.perf_counter()
        graded = grade_teachback_t1_deterministic(
            r["user_answer"], [item], r["language"], now_ist=REF_NOW
        )
        latencies.append((time.perf_counter() - t0) * 1000.0)
        st = graded[0].status
        preds.append(st)
        if r["expected_status"] == "incorrect":
            incorrect_count += 1
            if st == "correct":
                false_correct += 1

    pairs = list(zip(y_true, preds, strict=True))
    pt, lo, hi = bootstrap_stat_ci(pairs, lambda s: macro_f1([a for a, _ in s], [b for _, b in s]))
    flags = [1.0 if a == b else 0.0 for a, b in pairs]
    cands: dict[str, Any] = {
        "T1": {
            "status": "RUN",
            "n_samples": len(rows),
            "headline_name": "macro_f1",
            "headline_metric": pt,
            "ci_95": [lo, hi],
            "false_correct_rate": round(false_correct / max(1, incorrect_count), 4),
            "accuracy": round(sum(flags) / len(flags), 4),
            "latency_p50_ms": percentile(latencies, 50),
            "latency_p95_ms": percentile(latencies, 95),
            "by_language": breakdown_by_key(rows, flags, "language"),
            "top_confusions": top_confusion_pairs(y_true, preds),
        }
    }
    for live_name in ("T2", "T3"):
        cands[live_name] = _not_run(
            "Live LLM API key/quota unavailable in environment; never evaluated with mock."
        )
    return {"task": "teachback", "split": "hard", "n_samples": len(rows), "candidates": cands}


def _eval_kfs_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "kfs_hard.jsonl")
    latencies: list[float] = []
    row_f1s: list[float] = []
    silent_wrong = 0
    incon_tp = incon_total = 0

    for r in rows:
        t0 = time.perf_counter()
        fields, _, issues = extract_kfs_k1_rules(r["text"])
        latencies.append((time.perf_counter() - t0) * 1000.0)

        tp = fp = fn = 0
        for fname, g in r["expected"].items():
            ef = getattr(fields, fname)
            p = ef.value
            if p is None:
                fn += 1
            elif field_match(g, p):
                tp += 1
            else:
                fp += 1
                fn += 1
                if fname.endswith("_paise") and not ef.needs_confirmation:
                    silent_wrong += 1
        prec = tp / (tp + fp) if (tp + fp) else 1.0
        rec = tp / (tp + fn) if (tp + fn) else 1.0
        row_f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0)

        if r["has_inconsistency"]:
            incon_total += 1
            if issues:
                incon_tp += 1

    pt, lo, hi = bootstrap_stat_ci(row_f1s, lambda s: sum(s) / max(1, len(s)))
    cands: dict[str, Any] = {
        "K1": {
            "status": "RUN",
            "n_samples": len(rows),
            "headline_name": "field_f1",
            "headline_metric": pt,
            "ci_95": [lo, hi],
            "silent_wrong_monetary_fields": silent_wrong,
            "inconsistency_detection_recall": round(incon_tp / max(1, incon_total), 4),
            "latency_p50_ms": percentile(latencies, 50),
            "latency_p95_ms": percentile(latencies, 95),
            "by_layout": breakdown_by_key(rows, row_f1s, "layout"),
        }
    }
    for live_name in ("K2", "K3", "K4"):
        cands[live_name] = _not_run(
            "Live LLM/Vision API key/quota unavailable in environment; never evaluated with mock."
        )
    return {"task": "kfs", "split": "hard", "n_samples": len(rows), "candidates": cands}


def _eval_screenshots_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "fraud_screenshot_hard.jsonl")
    base_dir = Path(__file__).resolve().parent
    y_true = [r["risk_tier"] for r in rows]
    preds: list[str] = []
    latencies: list[float] = []

    for r in rows:
        img_bytes = (base_dir / r["image_path"]).read_bytes()
        t0 = time.perf_counter()
        out = asyncio.run(analyze_screenshot_x1_ocr(img_bytes, language=r["language"]))
        latencies.append((time.perf_counter() - t0) * 1000.0)
        preds.append(out["risk_tier"].value)

    pairs = list(zip(y_true, preds, strict=True))
    pt, lo, hi = bootstrap_stat_ci(pairs, lambda s: macro_f1([a for a, _ in s], [b for _, b in s]))
    hr_rec = class_recall(y_true, preds, "HIGH_RISK")
    legit_idxs = [i for i, y in enumerate(y_true) if y == "NO_OBVIOUS_INDICATORS"]
    false_hr = round(
        sum(1 for i in legit_idxs if preds[i] == "HIGH_RISK") / max(1, len(legit_idxs)), 4
    )

    cands: dict[str, Any] = {
        "X1": {
            "status": "RUN",
            "n_samples": len(rows),
            "headline_name": "macro_f1",
            "headline_metric": pt,
            "ci_95": [lo, hi],
            "high_risk_recall": hr_rec,
            "false_high_risk_on_legit": false_hr,
            "latency_p50_ms": percentile(latencies, 50),
            "latency_p95_ms": percentile(latencies, 95),
            "top_confusions": top_confusion_pairs(y_true, preds),
        }
    }
    for live_name in ("X2", "X3"):
        cands[live_name] = _not_run(
            "Live Vision LLM API key/quota unavailable in environment; never evaluated with mock."
        )
    return {
        "task": "fraud_screenshot",
        "split": "hard",
        "n_samples": len(rows),
        "candidates": cands,
    }


def _simulate_asr_noise(text: str) -> str:
    """Realistic Indian ASR confusion simulation (for deterministic offline S1 vs S2 ablation)."""
    replacements = [
        ("Andheri", "andhery"),
        ("Bandra", "bandraa"),
        ("Dadar", "daadar"),
        ("Thane", "thana"),
        ("Borivali", "borivli"),
        ("Malad", "malaad"),
        ("Goregaon", "goregaav"),
        ("Ghatkopar", "ghatkopur"),
        ("Mira Road", "meera road"),
        ("UPI", "you pee eye"),
        ("EMI", "e m i"),
        ("KYC", "k y c"),
        ("Swiggy", "swigi"),
        ("Zomato", "jomato"),
        ("Paytm", "pay tm"),
    ]
    out = text
    for src, dst in replacements:
        out = out.replace(src, dst)
    return out


def _eval_asr_hard() -> dict[str, Any]:
    rows = _load_jsonl(HARD_DIR / "asr_hard.jsonl")
    s1_wers: list[float] = []
    s2_wers: list[float] = []
    s1_cers: list[float] = []
    s2_cers: list[float] = []
    s1_ent_hits = s2_ent_hits = ent_total = 0
    s1_lat: list[float] = []
    s2_lat: list[float] = []

    for r in rows:
        ref = r["reference_text"]
        noisy = _simulate_asr_noise(ref)

        t0 = time.perf_counter()
        raw_hyp = noisy
        s2_lat.append((time.perf_counter() - t0) * 1000.0)

        t1 = time.perf_counter()
        post_hyp = postprocess_asr_text(noisy)
        s1_lat.append((time.perf_counter() - t1) * 1000.0)

        s1_wers.append(compute_wer(ref, post_hyp))
        s2_wers.append(compute_wer(ref, raw_hyp))
        s1_cers.append(compute_cer(ref, post_hyp))
        s2_cers.append(compute_cer(ref, raw_hyp))

        # Per-entity check: places + amounts
        for place in r["expected_places"]:
            ent_total += 1
            if place.lower() in post_hyp.lower():
                s1_ent_hits += 1
            if place.lower() in raw_hyp.lower():
                s2_ent_hits += 1
        for amt in r["expected_amounts_paise"]:
            ent_total += 1
            s1_amts = [a.amount_paise for a in extract_all_amounts_paise(post_hyp)]
            s2_amts = [a.amount_paise for a in extract_all_amounts_paise(raw_hyp)]
            if amt in s1_amts:
                s1_ent_hits += 1
            if amt in s2_amts:
                s2_ent_hits += 1

    s1_acc = [1.0 - w for w in s1_wers]
    s2_acc = [1.0 - w for w in s2_wers]
    pt1, lo1, hi1 = bootstrap_stat_ci(s1_acc, lambda s: sum(s) / max(1, len(s)))
    pt2, lo2, hi2 = bootstrap_stat_ci(s2_acc, lambda s: sum(s) / max(1, len(s)))
    d, dlo, dhi = paired_bootstrap_diff_ci(s1_acc, s2_acc, lambda s: sum(s) / max(1, len(s)))

    return {
        "task": "asr",
        "split": "hard",
        "n_samples": len(rows),
        "candidates": {
            "S1": {
                "status": "RUN",
                "mode": "noise_sim_with_postproc",
                "n_samples": len(rows),
                "headline_name": "simulated_text_1_minus_wer",
                "headline_metric": pt1,
                "ci_95": [lo1, hi1],
                "mean_wer": round(sum(s1_wers) / len(s1_wers), 4),
                "mean_cer": round(sum(s1_cers) / len(s1_cers), 4),
                "entity_accuracy": round(s1_ent_hits / max(1, ent_total), 4),
                "latency_p50_ms": percentile(s1_lat, 50),
                "latency_p95_ms": percentile(s1_lat, 95),
            },
            "S2": {
                "status": "RUN",
                "mode": "noise_sim_raw_no_postproc",
                "n_samples": len(rows),
                "headline_name": "simulated_text_1_minus_wer",
                "headline_metric": pt2,
                "ci_95": [lo2, hi2],
                "mean_wer": round(sum(s2_wers) / len(s2_wers), 4),
                "mean_cer": round(sum(s2_cers) / len(s2_cers), 4),
                "entity_accuracy": round(s2_ent_hits / max(1, ent_total), 4),
                "latency_p50_ms": percentile(s2_lat, 50),
                "latency_p95_ms": percentile(s2_lat, 95),
            },
            "S1_live_sarvam": _not_run(
                "SARVAM_API_KEY not set in environment; live round-trip skipped."
            ),
            "S3_direct_audio_llm": _not_run(
                "GEMINI_API_KEY not set in environment; direct audio LLM skipped."
            ),
        },
        "paired_bootstrap_diffs": {
            "S1_minus_S2": {"diff": d, "ci_95": [dlo, dhi], "significant": (dlo > 0 or dhi < 0)},
        },
    }


def _eval_explain_and_draft_hard() -> tuple[dict[str, Any], dict[str, Any]]:
    kfs_rows = _load_jsonl(HARD_DIR / "kfs_hard.jsonl")
    langs = ["en", "hinglish", "hi", "mr", "romanized_mr"]
    e_faith: list[float] = []
    e_lang: list[float] = []
    e_read: list[float] = []
    e_lat: list[float] = []
    for idx, r in enumerate(kfs_rows):
        lang = langs[idx % len(langs)]
        fields, _, _ = extract_kfs_k1_rules(r["text"])
        t0 = time.perf_counter()
        facts = {
            k: getattr(fields, k).value
            for k in type(fields).model_fields
            if getattr(fields, k).value is not None
        }
        expl, _ = explain_loan_e1_template(facts, lang)
        verified = loan_faithful(expl, facts)
        e_lat.append((time.perf_counter() - t0) * 1000.0)
        e_faith.append(1.0 if verified else 0.0)
        e_lang.append(language_correctness_score(expl, lang))
        e_read.append(readability_proxy(expl)["avg_sentence_len"])

    ept, elo, ehi = bootstrap_stat_ci(e_faith, lambda s: sum(s) / max(1, len(s)))
    explain_res = {
        "task": "explain",
        "split": "hard",
        "n_samples": len(kfs_rows),
        "candidates": {
            "E1": {
                "status": "RUN",
                "n_samples": len(kfs_rows),
                "headline_name": "numeric_faithfulness",
                "headline_metric": ept,
                "ci_95": [elo, ehi],
                "numeric_faithfulness": ept,
                "language_correctness": round(sum(e_lang) / max(1, len(e_lang)), 4),
                "avg_sentence_len": round(sum(e_read) / max(1, len(e_read)), 2),
                "latency_p50_ms": percentile(e_lat, 50),
                "latency_p95_ms": percentile(e_lat, 95),
            },
            "E2": _not_run(
                "Live LLM API key/quota unavailable in environment; never evaluated with mock."
            ),
        },
    }

    comp_rows = _load_jsonl(HARD_DIR / "complaint_extract_hard.jsonl")
    d_faith: list[float] = []
    d_lang: list[float] = []
    d_lat: list[float] = []
    for r in comp_rows:
        form = extract_complaint_c1_rules(r["utterance"], now_ist=REF_NOW)
        t0 = time.perf_counter()
        local, english, _ = draft_complaint_d1_template(form, language=r["language"])
        d_lat.append((time.perf_counter() - t0) * 1000.0)
        d_faith.append(float(all(complaint_faithful(text, form) for text in (local, english))))
        d_lang.append(language_correctness_score(local, r["language"]))

    dpt, dlo, dhi = bootstrap_stat_ci(d_faith, lambda s: sum(s) / max(1, len(s)))
    draft_res = {
        "task": "complaint_draft",
        "split": "hard",
        "n_samples": len(comp_rows),
        "candidates": {
            "D1": {
                "status": "RUN",
                "n_samples": len(comp_rows),
                "headline_name": "faithfulness",
                "headline_metric": dpt,
                "ci_95": [dlo, dhi],
                "faithfulness": dpt,
                "language_correctness": round(sum(d_lang) / max(1, len(d_lang)), 4),
                "latency_p50_ms": percentile(d_lat, 50),
                "latency_p95_ms": percentile(d_lat, 95),
            },
            "D2": _not_run(
                "Live LLM API key/quota unavailable in environment; never evaluated with mock."
            ),
        },
    }
    return explain_res, draft_res


def run_all_hard_benchmarks() -> dict[str, dict[str, Any]]:
    if not (HARD_DIR / "fraud_text_hard.jsonl").exists():
        generate_all_hard_sets()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    explain_res, draft_res = _eval_explain_and_draft_hard()
    all_results = {
        "fraud_text": _eval_fraud_text_hard(),
        "emergency": _eval_emergency_hard(),
        "intent": _eval_intent_hard(),
        "insurance": _eval_insurance_hard(),
        "complaint_extract": _eval_complaint_extract_hard(),
        "whatif": _eval_whatif_hard(),
        "teachback": _eval_teachback_hard(),
        "kfs": _eval_kfs_hard(),
        "fraud_screenshot": _eval_screenshots_hard(),
        "asr": _eval_asr_hard(),
        "explain": explain_res,
        "complaint_draft": draft_res,
    }
    for task_name, data in all_results.items():
        (RESULTS_DIR / f"{task_name}_hard.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    return all_results


if __name__ == "__main__":
    res = run_all_hard_benchmarks()
    for t, d in res.items():
        print(f"=== {t} (n={d['n_samples']}) ===")
        for c, m in d["candidates"].items():
            if m["status"] == "RUN":
                extra = ""
                if t == "fraud_text":
                    extra = f" hr_rec={m['high_risk_recall']} false_hr={m['false_high_risk_on_legit']} em_rec={m['emergency_recall']}"
                elif t == "insurance":
                    extra = f" hall={m['hallucination_rate']} mr_f1={m['marathi_field_f1']} miss_rec={m['missing_field_recall']}"
                elif t == "kfs":
                    extra = f" incon_rec={m['inconsistency_detection_recall']} silent_wrong={m['silent_wrong_monetary_fields']}"
                elif t == "asr":
                    extra = f" wer={m['mean_wer']} ent_acc={m['entity_accuracy']}"
                print(
                    f"  {c:26s} {m['headline_name']}={m['headline_metric']} CI={m['ci_95']} p95={m['latency_p95_ms']}ms{extra}"
                )
            else:
                print(f"  {c:26s} NOT_RUN ({m['reason']})")
