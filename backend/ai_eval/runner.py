from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from ai_eval.datasets.generate import DATASETS_DIR, generate_all_datasets
from ai_eval.faithfulness import complaint_faithful, loan_faithful
from ai_eval.metrics import (
    bootstrap_ci,
    breakdown_by_key,
    class_recall,
    compute_cer,
    compute_wer,
    field_match,
    macro_f1,
    percentile,
    readability_proxy,
    span_f1,
    top_confusion_pairs,
)
from app.ai.fraud.analyze import (
    analyze_fraud_f1_rules,
    analyze_fraud_f2_tfidf,
    analyze_fraud_f3_embedding,
    analyze_fraud_f4_llm,
    analyze_fraud_f5_hybrid_rules_llm,
    analyze_fraud_f6_hybrid_ml_llm,
    fit_fraud_classifiers,
)
from app.ai.fraud.complaint_draft import (
    draft_complaint_d1_template,
    draft_complaint_d2_verified_llm,
)
from app.ai.fraud.complaint_extract import (
    compute_missing_complaint_fields,
    extract_complaint_c1_rules,
    extract_complaint_c2_llm,
    merge_complaint_forms,
    run_complaint_extract_c3_slot_loop,
)
from app.ai.fraud.emergency import detect_emergency
from app.ai.fraud.screenshot import (
    analyze_screenshot_x1_ocr,
    analyze_screenshot_x2_multimodal,
    analyze_screenshot_x3_reconciled,
)
from app.ai.insurance.intake import (
    compute_missing_fields,
    extract_insurance_i1_rules,
    extract_insurance_i2_llm,
    extract_insurance_i3_ner_llm,
    merge_form_fields,
    run_insurance_intake_i4_slot_loop,
    run_insurance_intake_i5_react,
)
from app.ai.intent.router_service import (
    fit_intent_classifiers,
    route_intent_embedding,
    route_intent_hybrid,
    route_intent_llm,
    route_intent_rules,
    route_intent_tfidf,
)
from app.ai.lang.asr_post import postprocess_asr_text
from app.ai.lang.datetime_norm import IST
from app.ai.loan.explain import explain_loan_e1_template, explain_loan_e2_verified_llm
from app.ai.loan.kfs import extract_kfs_k1_rules, extract_kfs_k2_llm, extract_kfs_k3_validated
from app.ai.loan.teachback import (
    grade_teachback_t1_deterministic,
    grade_teachback_t2_llm,
    grade_teachback_t3_hybrid,
)
from app.ai.loan.whatif import (
    parse_whatif_w1_rules,
    parse_whatif_w2_llm,
    parse_whatif_w3_hybrid,
    simulate_emi_shortfall_deterministic,
)
from app.ai.schemas.fraud import FraudComplaintForm
from app.ai.schemas.insurance import InsuranceClaimForm
from app.ai.schemas.loan import TeachBackQuestionItem
from app.ai.speech.service import synthesize_speech, transcribe_audio
from app.services.ai.base import AIProvider, SpeechProvider
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.sarvam_provider import SarvamSpeechProvider

RESULTS_DIR = Path(__file__).resolve().parent / "results"
CACHE_DIR = Path(__file__).resolve().parent / "cache"
REF_NOW_IST = datetime(2026, 12, 18, 12, 0, tzinfo=IST)


def _stratified_cap(rows: list[dict[str, Any]], cap: int, key: str) -> list[dict[str, Any]]:
    if len(rows) <= cap:
        return rows
    groups: dict[Any, list[dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    out: list[dict[str, Any]] = []
    keys = list(groups.keys())
    idx = 0
    while len(out) < cap and any(groups.values()):
        k = keys[idx % len(keys)]
        if groups[k]:
            out.append(groups[k].pop(0))
        idx += 1
    return out


def _load_jsonl(name: str, split: str | None = None) -> list[dict[str, Any]]:
    path = DATASETS_DIR / name
    if not path.exists():
        generate_all_datasets(42)
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if split:
        return [r for r in rows if r.get("split") == split]
    return rows


def _make_live_providers(providers_mode: str) -> tuple[AIProvider | None, SpeechProvider | None]:
    if providers_mode == "offline":
        return None, None
    gkey = os.environ.get("GEMINI_API_KEY", "").strip()
    skey = os.environ.get("SARVAM_API_KEY", "").strip()
    gmodel = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite").strip()
    ai_p: AIProvider | None = None
    sp_p: SpeechProvider | None = None
    if gkey:
        ai_p = GeminiProvider(
            api_key=gkey,
            model=gmodel,
            timeout_s=30.0,
            max_retries=4,
            max_concurrency=2,
            circuit_breaker_threshold=50,
            circuit_breaker_reset_s=5.0,
            eval_cache_dir=str(CACHE_DIR),
        )
    if skey:
        sp_p = SarvamSpeechProvider(
            api_key=skey,
            asr_model=os.environ.get("SARVAM_ASR_MODEL", "saaras:v4"),
            tts_model=os.environ.get("SARVAM_TTS_MODEL", "bulbul:v3"),
            timeout_s=20.0,
            max_retries=1,
            max_concurrency=3,
        )
    return ai_p, sp_p


# ======================================================================
# 1. EMERGENCY
# ======================================================================
async def eval_emergency(split: str) -> dict[str, Any]:
    rows = _load_jsonl("emergency.jsonl", split)
    y_true: list[str] = []
    y_pred: list[str] = []
    correct_flags: list[float] = []
    latencies: list[float] = []

    for r in rows:
        t0 = time.perf_counter()
        res = detect_emergency(r["text"])
        latencies.append((time.perf_counter() - t0) * 1000)
        gt = "EMERGENCY" if r["emergency"] else "NORMAL"
        pr = "EMERGENCY" if res.emergency else "NORMAL"
        y_true.append(gt)
        y_pred.append(pr)
        correct_flags.append(1.0 if gt == pr else 0.0)

    rec = class_recall(y_true, y_pred, "EMERGENCY")
    neg_total = sum(1 for t in y_true if t == "NORMAL")
    fp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == "NORMAL" and p == "EMERGENCY")
    fpr = round(fp / max(1, neg_total), 4)
    mean_acc, ci_lo, ci_hi = bootstrap_ci(correct_flags)

    return {
        "task": "emergency",
        "split": split,
        "n_samples": len(rows),
        "candidates": {
            "rules_offline": {
                "status": "RUN",
                "headline_metric": rec,
                "headline_name": "emergency_recall",
                "ci_95": [ci_lo, ci_hi],
                "accuracy": mean_acc,
                "emergency_recall": rec,
                "false_positive_rate": fpr,
                "latency_p50_ms": percentile(latencies, 50),
                "latency_p95_ms": percentile(latencies, 95),
                "schema_validity": 1.0,
                "failure_rate": 0.0,
                "per_language": breakdown_by_key(rows, correct_flags, "language"),
                "top_errors": top_confusion_pairs(y_true, y_pred),
            }
        },
    }


# ======================================================================
# 2. INTENT ROUTING
# ======================================================================
async def eval_intent(
    split: str, ai_provider: AIProvider | None, live_cap: int = 24
) -> dict[str, Any]:
    dev_rows = _load_jsonl("intent.jsonl", "dev")
    rows = _load_jsonl("intent.jsonl", split)
    tfidf_m, emb_m = fit_intent_classifiers([(r["utterance"], r["intent"]) for r in dev_rows])

    candidates_out: dict[str, Any] = {}

    for name, fn in [
        ("rules", lambda u: route_intent_rules(u)),
        ("tfidf_lr", lambda u: route_intent_tfidf(u, tfidf_m)),
        ("embedding_lr", lambda u: route_intent_embedding(u, emb_m)),
    ]:
        y_true, y_pred, flags, lats = [], [], [], []
        for r in rows:
            t0 = time.perf_counter()
            lbl, _, _ = fn(r["utterance"])
            lats.append((time.perf_counter() - t0) * 1000)
            y_true.append(r["intent"])
            y_pred.append(lbl.value)
            flags.append(1.0 if r["intent"] == lbl.value else 0.0)
        mf1 = macro_f1(y_true, y_pred)
        em_rec = class_recall(y_true, y_pred, "FRAUD_LOST_MONEY")
        _, ci_lo, ci_hi = bootstrap_ci(flags)
        candidates_out[name] = {
            "status": "RUN",
            "headline_metric": mf1,
            "headline_name": "macro_f1",
            "ci_95": [ci_lo, ci_hi],
            "macro_f1": mf1,
            "emergency_recall": em_rec,
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": 1.0,
            "failure_rate": 0.0,
            "per_language": breakdown_by_key(rows, flags, "language"),
            "top_errors": top_confusion_pairs(y_true, y_pred),
        }

    # Live LLM & Hybrid candidates
    if ai_provider is None:
        for name in ("llm", "hybrid_rules_llm"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        for name, coro_fn in [
            ("llm", lambda u: route_intent_llm(u, ai_provider)),
            ("hybrid_rules_llm", lambda u: route_intent_hybrid(u, ai_provider)),
        ]:
            y_true, y_pred, flags, lats = [], [], [], []
            failures = 0
            for r in sub:
                t0 = time.perf_counter()
                try:
                    lbl, _, _ = await coro_fn(r["utterance"])
                    y_pred.append(lbl.value)
                except Exception:
                    failures += 1
                    y_pred.append("SMALLTALK_OR_UNKNOWN")
                lats.append((time.perf_counter() - t0) * 1000)
                y_true.append(r["intent"])
                flags.append(1.0 if y_true[-1] == y_pred[-1] else 0.0)
            mf1 = macro_f1(y_true, y_pred)
            em_rec = class_recall(y_true, y_pred, "FRAUD_LOST_MONEY")
            _, ci_lo, ci_hi = bootstrap_ci(flags)
            candidates_out[name] = {
                "status": "RUN",
                "n_evaluated": len(sub),
                "headline_metric": mf1,
                "headline_name": "macro_f1",
                "ci_95": [ci_lo, ci_hi],
                "macro_f1": mf1,
                "emergency_recall": em_rec,
                "latency_p50_ms": percentile(lats, 50),
                "latency_p95_ms": percentile(lats, 95),
                "schema_validity": round(1.0 - failures / max(1, len(sub)), 4),
                "failure_rate": round(failures / max(1, len(sub)), 4),
                "per_language": breakdown_by_key(sub, flags, "language"),
                "top_errors": top_confusion_pairs(y_true, y_pred),
            }

    return {"task": "intent", "split": split, "n_samples": len(rows), "candidates": candidates_out}


# ======================================================================
# 3. FRAUD TEXT
# ======================================================================
async def eval_fraud_text(
    split: str, ai_provider: AIProvider | None, live_cap: int = 24
) -> dict[str, Any]:
    dev_rows = _load_jsonl("fraud_text.jsonl", "dev")
    rows = _load_jsonl("fraud_text.jsonl", split)
    f2_bundle, f3_bundle = fit_fraud_classifiers(
        [(r["text"], r["risk_tier"], r["incident_category"]) for r in dev_rows]
    )

    def _score_predictions(
        sample_rows: list[dict], preds: list[dict], lats: list[float], failures: int = 0
    ) -> dict[str, Any]:
        t_true = [r["risk_tier"] for r in sample_rows]
        t_pred = [p["risk_tier"].value for p in preds]
        c_true = [r["incident_category"] for r in sample_rows]
        c_pred = [p["incident_category"].value for p in preds]
        em_true = ["EM" if r["emergency"] else "NO" for r in sample_rows]
        em_pred = ["EM" if p["emergency"] else "NO" for p in preds]

        flags = [1.0 if a == b else 0.0 for a, b in zip(t_true, t_pred, strict=True)]
        tier_f1 = macro_f1(t_true, t_pred)
        cat_f1 = macro_f1(c_true, c_pred)
        hr_rec = class_recall(t_true, t_pred, "HIGH_RISK")
        em_rec = class_recall(em_true, em_pred, "EM")

        legit_rows = [i for i, r in enumerate(sample_rows) if r.get("is_legitimate")]
        false_hr = sum(1 for i in legit_rows if t_pred[i] == "HIGH_RISK")
        false_hr_rate = round(false_hr / max(1, len(legit_rows)), 4)

        auth_pairs = [
            (r["payment_authorized_by_user"], p["payment_authorized_by_user"])
            for r, p in zip(sample_rows, preds, strict=True)
            if r.get("payment_authorized_by_user") is not None
        ]
        auth_acc = round(sum(1 for g, pr in auth_pairs if g is pr) / max(1, len(auth_pairs)), 4)
        _, ci_lo, ci_hi = bootstrap_ci(flags)

        return {
            "status": "RUN",
            "n_evaluated": len(sample_rows),
            "headline_metric": tier_f1,
            "headline_name": "tier_macro_f1",
            "ci_95": [ci_lo, ci_hi],
            "tier_macro_f1": tier_f1,
            "category_macro_f1": cat_f1,
            "high_risk_recall": hr_rec,
            "false_high_risk_on_legit": false_hr_rate,
            "emergency_recall": em_rec,
            "auth_vs_deception_accuracy": auth_acc,
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": round(1.0 - failures / max(1, len(sample_rows)), 4),
            "failure_rate": round(failures / max(1, len(sample_rows)), 4),
            "per_language": breakdown_by_key(sample_rows, flags, "language"),
            "top_errors": top_confusion_pairs(t_true, t_pred),
        }

    candidates_out: dict[str, Any] = {}
    for name, fn in [
        ("F1", lambda r: analyze_fraud_f1_rules(r["text"], r["language"])),
        ("F2", lambda r: analyze_fraud_f2_tfidf(r["text"], r["language"], f2_bundle)),
        ("F3", lambda r: analyze_fraud_f3_embedding(r["text"], r["language"], f3_bundle)),
    ]:
        preds, lats = [], []
        for r in rows:
            t0 = time.perf_counter()
            preds.append(fn(r))
            lats.append((time.perf_counter() - t0) * 1000)
        candidates_out[name] = _score_predictions(rows, preds, lats)

    if ai_provider is None:
        for name in ("F4", "F5", "F6"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        for name, coro_fn in [
            ("F4", lambda r: analyze_fraud_f4_llm(r["text"], ai_provider, r["language"])),
            (
                "F5",
                lambda r: analyze_fraud_f5_hybrid_rules_llm(r["text"], ai_provider, r["language"]),
            ),
            (
                "F6",
                lambda r: analyze_fraud_f6_hybrid_ml_llm(
                    r["text"], ai_provider, r["language"], f2_bundle
                ),
            ),
        ]:
            preds, lats = [], []
            failures = 0
            for r in sub:
                t0 = time.perf_counter()
                try:
                    preds.append(await coro_fn(r))
                except Exception:
                    failures += 1
                    preds.append(analyze_fraud_f1_rules(r["text"], r["language"]))
                lats.append((time.perf_counter() - t0) * 1000)
            candidates_out[name] = _score_predictions(sub, preds, lats, failures)

    return {
        "task": "fraud_text",
        "split": split,
        "n_samples": len(rows),
        "candidates": candidates_out,
    }


# ======================================================================
# 4. FRAUD SCREENSHOT
# ======================================================================
async def eval_fraud_screenshot(
    split: str, ai_provider: AIProvider | None, live_cap: int = 12
) -> dict[str, Any]:
    rows = _load_jsonl("fraud_screenshot.jsonl", split)
    candidates_out: dict[str, Any] = {}

    # X1: OCR + rules
    t_true, t_pred, cers, sf1s, flags, lats = [], [], [], [], [], []
    for r in rows:
        img_bytes = (DATASETS_DIR / r["image_path"]).read_bytes()
        t0 = time.perf_counter()
        out = await analyze_screenshot_x1_ocr(img_bytes, r["language"])
        lats.append((time.perf_counter() - t0) * 1000)
        cers.append(compute_cer(r["gold_text"], out["extracted_text"]))
        _, _, f1_s = span_f1(r["gold_spans"], [rf.matched_text for rf in out["red_flags"]])
        sf1s.append(f1_s)
        t_true.append(r["risk_tier"])
        t_pred.append(out["risk_tier"].value)
        flags.append(1.0 if r["risk_tier"] == out["risk_tier"].value else 0.0)

    mean_sf1, ci_lo, ci_hi = bootstrap_ci(sf1s)
    candidates_out["X1"] = {
        "status": "RUN",
        "n_evaluated": len(rows),
        "headline_metric": mean_sf1,
        "headline_name": "span_f1",
        "ci_95": [ci_lo, ci_hi],
        "span_f1": mean_sf1,
        "avg_ocr_cer": round(sum(cers) / max(1, len(cers)), 4),
        "tier_macro_f1": macro_f1(t_true, t_pred),
        "high_risk_recall": class_recall(t_true, t_pred, "HIGH_RISK"),
        "latency_p50_ms": percentile(lats, 50),
        "latency_p95_ms": percentile(lats, 95),
        "schema_validity": 1.0,
        "failure_rate": 0.0,
        "per_language": breakdown_by_key(rows, flags, "language"),
    }

    if ai_provider is None:
        for name in ("X2", "X3"):
            candidates_out[name] = {
                "status": "NOT_RUN",
                "reason": "No live multimodal LLM API key configured",
            }
    else:
        sub = rows[:live_cap]
        for name, coro_fn in [
            (
                "X2",
                lambda b, lang: analyze_screenshot_x2_multimodal(b, "image/png", ai_provider, lang),
            ),
            (
                "X3",
                lambda b, lang: analyze_screenshot_x3_reconciled(b, "image/png", ai_provider, lang),
            ),
        ]:
            t_true, t_pred, cers, sf1s, flags, lats = [], [], [], [], [], []
            failures = 0
            for r in sub:
                img_bytes = (DATASETS_DIR / r["image_path"]).read_bytes()
                t0 = time.perf_counter()
                try:
                    out = await coro_fn(img_bytes, r["language"])
                except Exception:
                    failures += 1
                    out = await analyze_screenshot_x1_ocr(img_bytes, r["language"])
                lats.append((time.perf_counter() - t0) * 1000)
                cers.append(compute_cer(r["gold_text"], out.get("extracted_text", "")))
                _, _, f1_s = span_f1(r["gold_spans"], [rf.matched_text for rf in out["red_flags"]])
                sf1s.append(f1_s)
                t_true.append(r["risk_tier"])
                t_pred.append(out["risk_tier"].value)
                flags.append(1.0 if r["risk_tier"] == out["risk_tier"].value else 0.0)
            mean_sf1, ci_lo, ci_hi = bootstrap_ci(sf1s)
            candidates_out[name] = {
                "status": "RUN",
                "n_evaluated": len(sub),
                "headline_metric": mean_sf1,
                "headline_name": "span_f1",
                "ci_95": [ci_lo, ci_hi],
                "span_f1": mean_sf1,
                "avg_ocr_cer": round(sum(cers) / max(1, len(cers)), 4),
                "tier_macro_f1": macro_f1(t_true, t_pred),
                "high_risk_recall": class_recall(t_true, t_pred, "HIGH_RISK"),
                "latency_p50_ms": percentile(lats, 50),
                "latency_p95_ms": percentile(lats, 95),
                "schema_validity": round(1.0 - failures / max(1, len(sub)), 4),
                "failure_rate": round(failures / max(1, len(sub)), 4),
                "per_language": breakdown_by_key(sub, flags, "language"),
            }

    return {
        "task": "fraud_screenshot",
        "split": split,
        "n_samples": len(rows),
        "candidates": candidates_out,
    }


# ======================================================================
# 5. LOAN KFS
# ======================================================================
async def eval_kfs(
    split: str, ai_provider: AIProvider | None, live_cap: int = 12
) -> dict[str, Any]:
    rows = _load_jsonl("kfs.jsonl", split)
    candidates_out: dict[str, Any] = {}

    def _eval_kfs_results(
        sample_rows: list[dict], outs: list[tuple], lats: list[float], failures: int = 0
    ) -> dict[str, Any]:
        doc_accs: list[float] = []
        silent_wrong_money = 0
        incon_total = 0
        incon_detected = 0
        money_fields = {
            "principal_paise",
            "emi_paise",
            "total_repayment_paise",
            "total_interest_paise",
            "processing_fee_paise",
        }

        for r, (fields, _missing, issues) in zip(sample_rows, outs, strict=True):
            gold = r["gold"]
            hits = 0
            for k, gv in gold.items():
                ef = getattr(fields, k)
                ok = field_match(gv, ef.value, fuzzy=(k == "first_due_date"))
                if ok:
                    hits += 1
                elif (
                    k in money_fields and not ef.needs_confirmation and ef.confidence_flag != "low"
                ):
                    silent_wrong_money += 1
            doc_accs.append(hits / len(gold))
            if r["inconsistent"]:
                incon_total += 1
                if issues:
                    incon_detected += 1

        mean_acc, ci_lo, ci_hi = bootstrap_ci(doc_accs)
        return {
            "status": "RUN",
            "n_evaluated": len(sample_rows),
            "headline_metric": mean_acc,
            "headline_name": "field_accuracy",
            "ci_95": [ci_lo, ci_hi],
            "field_accuracy": mean_acc,
            "silent_wrong_monetary_fields": silent_wrong_money,
            "inconsistency_detection_rate": round(incon_detected / max(1, incon_total), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": round(1.0 - failures / max(1, len(sample_rows)), 4),
            "failure_rate": round(failures / max(1, len(sample_rows)), 4),
            "per_language": breakdown_by_key(sample_rows, doc_accs, "language"),
        }

    outs, lats = [], []
    for r in rows:
        t0 = time.perf_counter()
        outs.append(extract_kfs_k1_rules(r["text"]))
        lats.append((time.perf_counter() - t0) * 1000)
    candidates_out["K1"] = _eval_kfs_results(rows, outs, lats)

    if ai_provider is None:
        for name in ("K2", "K3"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        for name, coro_fn in [
            ("K2", lambda txt: extract_kfs_k2_llm(txt, ai_provider)),
            ("K3", lambda txt: extract_kfs_k3_validated(txt, ai_provider)),
        ]:
            outs, lats = [], []
            failures = 0
            for r in sub:
                t0 = time.perf_counter()
                try:
                    outs.append(await coro_fn(r["text"]))
                except Exception:
                    failures += 1
                    outs.append(extract_kfs_k1_rules(r["text"]))
                lats.append((time.perf_counter() - t0) * 1000)
            candidates_out[name] = _eval_kfs_results(sub, outs, lats, failures)

    return {"task": "kfs", "split": split, "n_samples": len(rows), "candidates": candidates_out}


# ======================================================================
# 6. LOAN WHAT-IF
# ======================================================================
async def eval_whatif(
    split: str, ai_provider: AIProvider | None, live_cap: int = 16
) -> dict[str, Any]:
    rows = _load_jsonl("whatif.jsonl", split)
    candidates_out: dict[str, Any] = {}

    def _score_wi(
        sample_rows: list[dict], parsed_list: list[list], lats: list[float], failures: int = 0
    ) -> dict[str, Any]:
        flags: list[float] = []
        wrong_sign = 0
        for r, scenarios in zip(sample_rows, parsed_list, strict=True):
            p = scenarios[0]
            g = r["gold"]
            if p.direction != g["direction"]:
                wrong_sign += 1
            ok = p.direction == g["direction"] and p.scope == g["scope"]
            if "delta_amount_paise" in g:
                ok = ok and (p.delta_amount_paise == g["delta_amount_paise"])
            if "percentage_change" in g:
                ok = ok and (p.percentage_change == g["percentage_change"])
            if "days_off" in g:
                ok = ok and (p.days_off == g["days_off"])
            from ai_eval.projection_fixture import simulation_args
            from app.ai.loan.cashflow import MissingPlan
            try:
                simulate_emi_shortfall_deterministic(p,**simulation_args(r["budget"]))
            except MissingPlan:
                ok=False
            flags.append(1.0 if ok else 0.0)
        acc, ci_lo, ci_hi = bootstrap_ci(flags)
        return {
            "status": "RUN",
            "n_evaluated": len(sample_rows),
            "headline_metric": acc,
            "headline_name": "exact_param_accuracy",
            "ci_95": [ci_lo, ci_hi],
            "exact_param_accuracy": acc,
            "wrong_sign_rate": round(wrong_sign / max(1, len(sample_rows)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": round(1.0 - failures / max(1, len(sample_rows)), 4),
            "failure_rate": round(failures / max(1, len(sample_rows)), 4),
            "per_language": breakdown_by_key(sample_rows, flags, "language"),
        }

    parsed, lats = [], []
    for r in rows:
        t0 = time.perf_counter()
        parsed.append(parse_whatif_w1_rules(r["utterance"], r["language"]))
        lats.append((time.perf_counter() - t0) * 1000)
    candidates_out["W1"] = _score_wi(rows, parsed, lats)

    if ai_provider is None:
        for name in ("W2", "W3"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        for name, coro_fn in [
            ("W2", lambda r: parse_whatif_w2_llm(r["utterance"], r["language"], ai_provider)),
            ("W3", lambda r: parse_whatif_w3_hybrid(r["utterance"], r["language"], ai_provider)),
        ]:
            parsed, lats = [], []
            failures = 0
            for r in sub:
                t0 = time.perf_counter()
                try:
                    parsed.append(await coro_fn(r))
                except Exception:
                    failures += 1
                    parsed.append(parse_whatif_w1_rules(r["utterance"], r["language"]))
                lats.append((time.perf_counter() - t0) * 1000)
            candidates_out[name] = _score_wi(sub, parsed, lats, failures)

    return {"task": "whatif", "split": split, "n_samples": len(rows), "candidates": candidates_out}


# ======================================================================
# 7. LOAN TEACH-BACK
# ======================================================================
async def eval_teachback(
    split: str, ai_provider: AIProvider | None, live_cap: int = 16
) -> dict[str, Any]:
    rows = _load_jsonl("teachback.jsonl", split)
    candidates_out: dict[str, Any] = {}

    def _score_tb(
        sample_rows: list[dict], pred_statuses: list[str], lats: list[float], failures: int = 0
    ) -> dict[str, Any]:
        y_true = [r["gold_status"] for r in sample_rows]
        flags = [1.0 if g == p else 0.0 for g, p in zip(y_true, pred_statuses, strict=True)]
        non_correct = [i for i, g in enumerate(y_true) if g != "correct"]
        false_correct = sum(1 for i in non_correct if pred_statuses[i] == "correct")
        acc, ci_lo, ci_hi = bootstrap_ci(flags)
        return {
            "status": "RUN",
            "n_evaluated": len(sample_rows),
            "headline_metric": acc,
            "headline_name": "grading_accuracy",
            "ci_95": [ci_lo, ci_hi],
            "grading_accuracy": acc,
            "false_correct_rate": round(false_correct / max(1, len(non_correct)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": round(1.0 - failures / max(1, len(sample_rows)), 4),
            "failure_rate": round(failures / max(1, len(sample_rows)), 4),
            "per_language": breakdown_by_key(sample_rows, flags, "language"),
        }

    preds, lats = [], []
    for r in rows:
        item = TeachBackQuestionItem(
            item_id="q1",
            field="total_repayment_paise",
            prompt="Total?",
            expected_value=r["expected_paise"],
        )
        t0 = time.perf_counter()
        out = grade_teachback_t1_deterministic(
            r["user_answer"], [item], r["language"], now_ist=REF_NOW_IST
        )
        lats.append((time.perf_counter() - t0) * 1000)
        preds.append(out[0].status)
    candidates_out["T1"] = _score_tb(rows, preds, lats)

    if ai_provider is None:
        for name in ("T2", "T3"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        for name, coro_fn in [
            (
                "T2",
                lambda r, it: grade_teachback_t2_llm(
                    r["user_answer"], [it], r["language"], ai_provider
                ),
            ),
            (
                "T3",
                lambda r, it: grade_teachback_t3_hybrid(
                    r["user_answer"], [it], r["language"], ai_provider, now_ist=REF_NOW_IST
                ),
            ),
        ]:
            preds, lats = [], []
            failures = 0
            for r in sub:
                item = TeachBackQuestionItem(
                    item_id="q1",
                    field="total_repayment_paise",
                    prompt="Total?",
                    expected_value=r["expected_paise"],
                )
                t0 = time.perf_counter()
                try:
                    out = await coro_fn(r, item)
                    preds.append(out[0].status)
                except Exception:
                    failures += 1
                    preds.append("unclear")
                lats.append((time.perf_counter() - t0) * 1000)
            candidates_out[name] = _score_tb(sub, preds, lats, failures)

    return {
        "task": "teachback",
        "split": split,
        "n_samples": len(rows),
        "candidates": candidates_out,
    }


# ======================================================================
# 8. LOAN EXPLAIN & COMPLAINT DRAFT
# ======================================================================
async def eval_explain(
    split: str, ai_provider: AIProvider | None, live_cap: int = 10
) -> dict[str, Any]:
    rows = _load_jsonl("kfs.jsonl", split)
    candidates_out: dict[str, Any] = {}

    e1_faith, e1_read, lats = [], [], []
    for r in rows:
        t0 = time.perf_counter()
        txt, _ = explain_loan_e1_template(r["gold"], r["language"])
        lats.append((time.perf_counter() - t0) * 1000)
        e1_faith.append(float(loan_faithful(txt, r["gold"])))
        e1_read.append(readability_proxy(txt)["avg_sentence_len"])
    m, lo, hi = bootstrap_ci(e1_faith)
    candidates_out["E1"] = {
        "status": "RUN",
        "n_evaluated": len(rows),
        "headline_metric": m,
        "headline_name": "numeric_faithfulness",
        "ci_95": [lo, hi],
        "numeric_faithfulness": m,
        "avg_sentence_len": round(sum(e1_read) / max(1, len(e1_read)), 2),
        "latency_p50_ms": percentile(lats, 50),
        "latency_p95_ms": percentile(lats, 95),
        "schema_validity": 1.0,
        "failure_rate": 0.0,
    }

    if ai_provider is None:
        candidates_out["E2"] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        e2_faith, e2_read, lats, fb_count = [], [], [], 0
        for r in sub:
            t0 = time.perf_counter()
            txt, _, verified, used_fb = await explain_loan_e2_verified_llm(
                r["gold"], r["language"], ai_provider
            )
            lats.append((time.perf_counter() - t0) * 1000)
            e2_faith.append(float(loan_faithful(txt, r["gold"])))
            if used_fb:
                fb_count += 1
            e2_read.append(readability_proxy(txt)["avg_sentence_len"])
        m, lo, hi = bootstrap_ci(e2_faith)
        candidates_out["E2"] = {
            "status": "RUN",
            "n_evaluated": len(sub),
            "headline_metric": m,
            "headline_name": "numeric_faithfulness",
            "ci_95": [lo, hi],
            "numeric_faithfulness": m,
            "template_fallback_rate": round(fb_count / max(1, len(sub)), 4),
            "avg_sentence_len": round(sum(e2_read) / max(1, len(e2_read)), 2),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": 1.0,
            "failure_rate": 0.0,
        }

    return {"task": "explain", "split": split, "n_samples": len(rows), "candidates": candidates_out}


async def eval_complaint_draft(
    split: str, ai_provider: AIProvider | None, live_cap: int = 10
) -> dict[str, Any]:
    rows = _load_jsonl("complaint_extract.jsonl", split)
    candidates_out: dict[str, Any] = {}

    d1_faith, lats = [], []
    for r in rows:
        form = extract_complaint_c1_rules(r["utterance"], now_ist=REF_NOW_IST)
        t0 = time.perf_counter()
        _loc, _en, _ch = draft_complaint_d1_template(form, r["language"])
        lats.append((time.perf_counter() - t0) * 1000)
        d1_faith.append(float(all(complaint_faithful(t, form) for t in (_loc, _en))))
    m, lo, hi = bootstrap_ci(d1_faith)
    candidates_out["D1"] = {
        "status": "RUN",
        "n_evaluated": len(rows),
        "headline_metric": m,
        "headline_name": "faithfulness",
        "ci_95": [lo, hi],
        "faithfulness": m,
        "latency_p50_ms": percentile(lats, 50),
        "latency_p95_ms": percentile(lats, 95),
        "schema_validity": 1.0,
        "failure_rate": 0.0,
    }

    if ai_provider is None:
        candidates_out["D2"] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = rows[:live_cap]
        d2_faith, lats, fb_count = [], [], 0
        for r in sub:
            form = extract_complaint_c1_rules(r["utterance"], now_ist=REF_NOW_IST)
            t0 = time.perf_counter()
            local, english, _, _, used_fb = await draft_complaint_d2_verified_llm(
                form, r["language"], "Ramesh Kumar", ai_provider
            )
            lats.append((time.perf_counter() - t0) * 1000)
            d2_faith.append(float(all(complaint_faithful(t, form) for t in (local, english))))
            if used_fb:
                fb_count += 1
        m, lo, hi = bootstrap_ci(d2_faith)
        candidates_out["D2"] = {
            "status": "RUN",
            "n_evaluated": len(sub),
            "headline_metric": m,
            "headline_name": "faithfulness",
            "ci_95": [lo, hi],
            "faithfulness": m,
            "template_fallback_rate": round(fb_count / max(1, len(sub)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": 1.0,
            "failure_rate": 0.0,
        }

    return {
        "task": "complaint_draft",
        "split": split,
        "n_samples": len(rows),
        "candidates": candidates_out,
    }


# ======================================================================
# 9. INSURANCE INTAKE (I1 - I5 with scripted user simulator)
# ======================================================================
def _simulate_user_reply(missing_fields: list[str], sim_answers: dict[str, str]) -> str:
    parts = [sim_answers[f] for f in missing_fields[:2] if f in sim_answers]
    return ". ".join(parts) if parts else "Pata nahi."


async def eval_insurance(
    split: str, ai_provider: AIProvider | None, live_cap: int = 12
) -> dict[str, Any]:
    rows = _load_jsonl("insurance.jsonl", split)
    eval_fields = [
        "incident_date",
        "incident_time",
        "location",
        "injury_occurred",
        "injury_body_part",
        "vehicle_damage",
        "vehicle_type",
    ]
    fuzzy_fields = {"location", "vehicle_damage", "vehicle_type"}
    candidates_out: dict[str, Any] = {}

    async def _run_candidate(name: str, sample_rows: list[dict]) -> dict[str, Any]:
        f1s: list[float] = []
        hallucinations = 0
        total_filled = 0
        turns_list: list[int] = []
        completed_3 = 0
        miss_tp, miss_fn = 0, 0
        lats: list[float] = []
        failures = 0

        for r in sample_rows:
            form = InsuranceClaimForm()
            utt = r["utterance"]
            sim_ans = r.get("simulator_answers") or {}
            turns = 0

            for turn_idx in range(3):
                turns = turn_idx + 1
                t0 = time.perf_counter()
                try:
                    if name == "I1":
                        ext = extract_insurance_i1_rules(utt, now_ist=REF_NOW_IST)
                        form = merge_form_fields(form, ext)
                        m_req, _ = compute_missing_fields(form)
                        ready = (not m_req) or (turns >= 3)
                    elif name == "I2":
                        ext = await extract_insurance_i2_llm(utt, ai_provider, now_ist=REF_NOW_IST)  # type: ignore[arg-type]
                        form = merge_form_fields(form, ext)
                        m_req, _ = compute_missing_fields(form)
                        ready = (not m_req) or (turns >= 3)
                    elif name == "I3":
                        ext = await extract_insurance_i3_ner_llm(
                            utt, ai_provider, now_ist=REF_NOW_IST
                        )  # type: ignore[arg-type]
                        form = merge_form_fields(form, ext)
                        m_req, _ = compute_missing_fields(form)
                        ready = (not m_req) or (turns >= 3)
                    elif name == "I4":
                        res = await run_insurance_intake_i4_slot_loop(
                            utt,
                            language=r["language"],
                            current_form=form,
                            turn_index=turn_idx,
                            provider=ai_provider,
                            now_ist=REF_NOW_IST,  # type: ignore[arg-type]
                        )
                        form = res["updated_form"]
                        m_req = res["missing_required"]
                        ready = res["ready_for_review"]
                    else:  # I5 ReAct
                        res = await run_insurance_intake_i5_react(
                            utt,
                            language=r["language"],
                            current_form=form,
                            turn_index=turn_idx,
                            provider=ai_provider,
                            now_ist=REF_NOW_IST,  # type: ignore[arg-type]
                        )
                        form = res["updated_form"]
                        m_req = res["missing_required"]
                        ready = res["ready_for_review"]
                except Exception:
                    failures += 1
                    m_req, _ = compute_missing_fields(form)
                    ready = True
                lats.append((time.perf_counter() - t0) * 1000)

                if turn_idx == 0 and r["completeness"] == "incomplete":
                    # Check missing-field detection recall on turn 0
                    for mf in sim_ans:
                        if mf in m_req:
                            miss_tp += 1
                        else:
                            miss_fn += 1

                if ready or not m_req:
                    break
                utt = _simulate_user_reply(m_req, sim_ans)

            turns_list.append(turns)
            m_final, _ = compute_missing_fields(form)
            if not m_final:
                completed_3 += 1

            gold = r["gold"]
            tp = fp = fn = 0
            for k in eval_fields:
                gv = gold.get(k)
                pv = getattr(form, k).value
                if pv is not None:
                    total_filled += 1
                if gv is not None and pv is not None:
                    if field_match(gv, pv, fuzzy=(k in fuzzy_fields)):
                        tp += 1
                    else:
                        fp += 1
                        hallucinations += 1
                elif gv is None and pv is not None:
                    fp += 1
                    hallucinations += 1
                elif gv is not None and pv is None:
                    fn += 1
            prec = tp / (tp + fp) if (tp + fp) else 0.0
            rec = tp / (tp + fn) if (tp + fn) else 0.0
            f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0)

        mean_f1, ci_lo, ci_hi = bootstrap_ci(f1s)
        return {
            "status": "RUN",
            "n_evaluated": len(sample_rows),
            "headline_metric": mean_f1,
            "headline_name": "field_f1",
            "ci_95": [ci_lo, ci_hi],
            "field_f1": mean_f1,
            "hallucination_rate": round(hallucinations / max(1, total_filled), 4),
            "missing_field_recall": round(miss_tp / max(1, miss_tp + miss_fn), 4),
            "avg_turns": round(sum(turns_list) / max(1, len(turns_list)), 2),
            "completion_within_3_turns": round(completed_3 / max(1, len(sample_rows)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": round(1.0 - failures / max(1, len(lats)), 4),
            "failure_rate": round(failures / max(1, len(lats)), 4),
            "per_language": breakdown_by_key(sample_rows, f1s, "language"),
            "per_completeness": breakdown_by_key(sample_rows, f1s, "completeness"),
        }

    candidates_out["I1"] = await _run_candidate("I1", rows)
    if ai_provider is None:
        for name in ("I2", "I3", "I4", "I5"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = _stratified_cap(rows, live_cap, "completeness")
        for name in ("I2", "I3", "I4", "I5"):
            candidates_out[name] = await _run_candidate(name, sub)

    return {
        "task": "insurance",
        "split": split,
        "n_samples": len(rows),
        "candidates": candidates_out,
    }


# ======================================================================
# 10. COMPLAINT EXTRACT (C1 - C3)
# ======================================================================
async def eval_complaint_extract(
    split: str, ai_provider: AIProvider | None, live_cap: int = 12
) -> dict[str, Any]:
    rows = _load_jsonl("complaint_extract.jsonl", split)
    eval_fields = [
        "amount_paise",
        "incident_date",
        "channel",
        "payment_mode",
        "user_initiated_payment",
    ]
    candidates_out: dict[str, Any] = {}

    async def _run_c(name: str, sample_rows: list[dict]) -> dict[str, Any]:
        f1s: list[float] = []
        hallucinations = 0
        total_filled = 0
        turns_list: list[int] = []
        completed_3 = 0
        miss_tp, miss_fn = 0, 0
        lats: list[float] = []
        failures = 0

        for r in sample_rows:
            form = FraudComplaintForm()
            utt = r["utterance"]
            sim_ans = r.get("simulator_answers") or {}
            turns = 0
            for turn_idx in range(3):
                turns = turn_idx + 1
                t0 = time.perf_counter()
                try:
                    if name == "C1":
                        ext = extract_complaint_c1_rules(utt, now_ist=REF_NOW_IST)
                        form = merge_complaint_forms(form, ext)
                        missing = compute_missing_complaint_fields(form)
                        ready = (not missing) or (turns >= 3)
                    elif name == "C2":
                        ext = await extract_complaint_c2_llm(utt, ai_provider, now_ist=REF_NOW_IST)  # type: ignore[arg-type]
                        form = merge_complaint_forms(form, ext)
                        missing = compute_missing_complaint_fields(form)
                        ready = (not missing) or (turns >= 3)
                    else:
                        res = await run_complaint_extract_c3_slot_loop(
                            utt,
                            language=r["language"],
                            current_form=form,
                            turn_index=turn_idx,
                            provider=ai_provider,
                            now_ist=REF_NOW_IST,  # type: ignore[arg-type]
                        )
                        form = res["updated_form"]
                        missing = res["missing_fields"]
                        ready = res["ready_for_review"]
                except Exception:
                    failures += 1
                    missing = compute_missing_complaint_fields(form)
                    ready = True
                lats.append((time.perf_counter() - t0) * 1000)

                if turn_idx == 0 and r["completeness"] == "incomplete":
                    for mf in sim_ans:
                        if mf in missing:
                            miss_tp += 1
                        else:
                            miss_fn += 1

                if ready or not missing:
                    break
                utt = _simulate_user_reply(missing, sim_ans)

            turns_list.append(turns)
            if not compute_missing_complaint_fields(form):
                completed_3 += 1

            gold = r["gold"]
            tp = fp = fn = 0
            for k in eval_fields:
                gv = gold.get(k)
                pv = getattr(form, k).value
                if pv is not None:
                    total_filled += 1
                if gv is not None and pv is not None:
                    if field_match(gv, pv, fuzzy=(k in {"channel", "payment_mode"})):
                        tp += 1
                    else:
                        fp += 1
                        hallucinations += 1
                elif gv is None and pv is not None:
                    fp += 1
                    hallucinations += 1
                elif gv is not None and pv is None:
                    fn += 1
            prec = tp / (tp + fp) if (tp + fp) else 0.0
            rec = tp / (tp + fn) if (tp + fn) else 0.0
            f1s.append((2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0)

        mean_f1, ci_lo, ci_hi = bootstrap_ci(f1s)
        return {
            "status": "RUN",
            "n_evaluated": len(sample_rows),
            "headline_metric": mean_f1,
            "headline_name": "field_f1",
            "ci_95": [ci_lo, ci_hi],
            "field_f1": mean_f1,
            "hallucination_rate": round(hallucinations / max(1, total_filled), 4),
            "missing_field_recall": round(miss_tp / max(1, miss_tp + miss_fn), 4),
            "avg_turns": round(sum(turns_list) / max(1, len(turns_list)), 2),
            "completion_within_3_turns": round(completed_3 / max(1, len(sample_rows)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": round(1.0 - failures / max(1, len(lats)), 4),
            "failure_rate": round(failures / max(1, len(lats)), 4),
            "per_language": breakdown_by_key(sample_rows, f1s, "language"),
        }

    candidates_out["C1"] = await _run_c("C1", rows)
    if ai_provider is None:
        for name in ("C2", "C3"):
            candidates_out[name] = {"status": "NOT_RUN", "reason": "No live LLM API key configured"}
    else:
        sub = _stratified_cap(rows, live_cap, "completeness")
        for name in ("C2", "C3"):
            candidates_out[name] = await _run_c(name, sub)

    return {
        "task": "complaint_extract",
        "split": split,
        "n_samples": len(rows),
        "candidates": candidates_out,
    }


# ======================================================================
# 11. ASR PATH (S1, S2, S3, S4)
# ======================================================================
async def eval_asr(
    split: str, speech_provider: SpeechProvider | None, ai_provider: AIProvider | None
) -> dict[str, Any]:
    utterances = [
        (
            "hinglish",
            "Kal shaam 7 baje Andheri station ke paas bike slip ho gayi",
            "Kal shaam 7 baja Andery station ke paas bike slip ho gayi",
        ),
        (
            "hinglish",
            "Mere account se do hazaar rupaye UPI se kat gaye",
            "Mere account se do hajar rupaye you pi eye se kat gaye",
        ),
        (
            "hinglish",
            "Pehli EMI paanch sau rupaye Bandra mein bharna hai",
            "Pehli ee em eye panch so rupaye Bandhra mein bharna hai",
        ),
        (
            "hinglish",
            "KYC update ke liye QR code scan karne ko bola",
            "kay why see update ke liye queue are code scan karne ko bola",
        ),
        (
            "en",
            "Yesterday evening at 7 PM near Dadar station my bike slipped",
            "Yesterday evening at 7 PM near Daddar station my bike slipped",
        ),
        (
            "hinglish",
            "Borivali se Kurla jaate waqt dhai hazaar ka nuksaan hua",
            "Borivli se Koorla jaate waqt dai hajar ka nuksaan hua",
        ),
    ]

    # S4 / Noise-injection ablation (always runnable offline)
    s2_wers, s1_wers = [], []
    for _lang, clean, noisy in utterances:
        s2_wers.append(compute_wer(clean, noisy))
        s1_wers.append(compute_wer(clean, postprocess_asr_text(noisy)))

    candidates_out: dict[str, Any] = {
        "S4_on_device_noise_sim": {
            "status": "RUN",
            "n_evaluated": len(utterances),
            "headline_metric": round(1.0 - sum(s2_wers) / len(s2_wers), 4),
            "headline_name": "simulated_text_1_minus_wer",
            "avg_wer": round(sum(s2_wers) / len(s2_wers), 4),
            "avg_wer_after_postproc": round(sum(s1_wers) / len(s1_wers), 4),
            "schema_validity": 1.0,
            "failure_rate": 0.0,
        }
    }

    synthesized_clips: list[tuple[str, str, bytes, str]] = []
    if speech_provider is None:
        candidates_out["S1"] = {"status": "NOT_RUN", "reason": "No SARVAM_API_KEY configured"}
        candidates_out["S2"] = {"status": "NOT_RUN", "reason": "No SARVAM_API_KEY configured"}
    else:
        s1_w, s2_w, s1_c, s2_c, lats = [], [], [], [], []
        failures = 0
        for lang, clean, _noisy in utterances[:4]:
            try:
                _, synth, _ = await synthesize_speech(clean, lang, speech_provider)
                synthesized_clips.append((lang, clean, synth.audio_bytes, synth.mime_type))
                t0 = time.perf_counter()
                tr1 = await transcribe_audio(
                    synth.audio_bytes,
                    synth.mime_type,
                    lang,
                    speech_provider,
                    apply_postprocessing=True,
                )
                lats.append((time.perf_counter() - t0) * 1000)
                s1_w.append(compute_wer(clean, tr1.transcript))
                s2_w.append(compute_wer(clean, tr1.raw_transcript))
                s1_c.append(compute_cer(clean, tr1.transcript))
                s2_c.append(compute_cer(clean, tr1.raw_transcript))
            except Exception:
                failures += 1
        avg_w1 = round(sum(s1_w) / max(1, len(s1_w)), 4)
        avg_w2 = round(sum(s2_w) / max(1, len(s2_w)), 4)
        candidates_out["S1"] = {
            "status": "RUN",
            "n_evaluated": len(s1_w),
            "headline_metric": round(1.0 - avg_w1, 4),
            "headline_name": "synthetic_audio_1_minus_wer",
            "avg_wer": avg_w1,
            "avg_cer": round(sum(s1_c) / max(1, len(s1_c)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": 1.0,
            "failure_rate": round(failures / 4, 4),
        }
        candidates_out["S2"] = {
            "status": "RUN",
            "n_evaluated": len(s2_w),
            "headline_metric": round(1.0 - avg_w2, 4),
            "headline_name": "synthetic_audio_1_minus_wer",
            "avg_wer": avg_w2,
            "avg_cer": round(sum(s2_c) / max(1, len(s2_c)), 4),
            "latency_p50_ms": percentile(lats, 50),
            "latency_p95_ms": percentile(lats, 95),
            "schema_validity": 1.0,
            "failure_rate": round(failures / 4, 4),
        }

    if ai_provider is None or not ai_provider.supports_audio or not synthesized_clips:
        candidates_out["S3"] = {
            "status": "NOT_RUN",
            "reason": "Requires both live audio-capable LLM and synthesized speech clips",
        }
    else:
        from app.services.ai.base import MediaInput

        s3_w, s3_c, s3_lats = [], [], []
        s3_fail = 0
        for lang, clean, audio_bytes, mime in synthesized_clips:
            try:
                t0 = time.perf_counter()
                res = await ai_provider.generate_text(
                    system="Transcribe the attached audio verbatim in Roman script (Hinglish/English). Return ONLY the transcript text with no commentary.",
                    user=f"Language hint: {lang}. Transcribe this audio.",
                    audio=MediaInput(data=audio_bytes, mime_type=mime),
                    temperature=0.0,
                    max_tokens=256,
                )
                s3_lats.append((time.perf_counter() - t0) * 1000)
                tr_text = postprocess_asr_text(res.text.strip())
                s3_w.append(compute_wer(clean, tr_text))
                s3_c.append(compute_cer(clean, tr_text))
            except Exception:
                s3_fail += 1
        avg_w3 = round(sum(s3_w) / max(1, len(s3_w)), 4)
        candidates_out["S3"] = {
            "status": "RUN",
            "n_evaluated": len(s3_w),
            "headline_metric": round(1.0 - avg_w3, 4),
            "headline_name": "synthetic_audio_1_minus_wer",
            "avg_wer": avg_w3,
            "avg_cer": round(sum(s3_c) / max(1, len(s3_c)), 4),
            "latency_p50_ms": percentile(s3_lats, 50),
            "latency_p95_ms": percentile(s3_lats, 95),
            "schema_validity": 1.0,
            "failure_rate": round(s3_fail / max(1, len(synthesized_clips)), 4),
        }

    return {
        "task": "asr",
        "split": split,
        "n_samples": len(utterances),
        "candidates": candidates_out,
    }


async def run_tasks(
    task: str,
    split: str,
    providers_mode: str = "auto",
    seed: int = 42,
) -> dict[str, Any]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ai_p, sp_p = _make_live_providers(providers_mode)

    all_tasks = [
        "emergency",
        "intent",
        "fraud_text",
        "fraud_screenshot",
        "kfs",
        "whatif",
        "teachback",
        "explain",
        "insurance",
        "complaint_extract",
        "complaint_draft",
        "asr",
    ]
    selected = all_tasks if task == "all" else [task]
    results: dict[str, Any] = {}

    for t in selected:
        if t == "emergency":
            res = await eval_emergency(split)
        elif t == "intent":
            res = await eval_intent(split, ai_p)
        elif t == "fraud_text":
            res = await eval_fraud_text(split, ai_p)
        elif t == "fraud_screenshot":
            res = await eval_fraud_screenshot(split, ai_p)
        elif t == "kfs":
            res = await eval_kfs(split, ai_p)
        elif t == "whatif":
            res = await eval_whatif(split, ai_p)
        elif t == "teachback":
            res = await eval_teachback(split, ai_p)
        elif t == "explain":
            res = await eval_explain(split, ai_p)
        elif t == "insurance":
            res = await eval_insurance(split, ai_p)
        elif t == "complaint_extract":
            res = await eval_complaint_extract(split, ai_p)
        elif t == "complaint_draft":
            res = await eval_complaint_draft(split, ai_p)
        elif t == "asr":
            res = await eval_asr(split, sp_p, ai_p)
        else:
            raise ValueError(f"Unknown task: {t}")

        results[t] = res
        out_path = RESULTS_DIR / f"{t}_{split}.json"
        out_path.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    return results
