from __future__ import annotations

from pathlib import Path
from typing import Any

from app.ai.schemas.common import SelectedConfig

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
RESULTS_DIR = BACKEND_DIR / "ai_eval" / "results"
DOCS_REPORT_PATH = REPO_ROOT / "docs" / "ai-benchmark-report.md"


def generate_benchmark_report(
    loaded_results: dict[str, dict[str, Any]],
    cfg: SelectedConfig,
    *,
    split: str = "hard",
) -> str:
    """Render reproducible benchmark report with CIs, paired diffs, UCI SMS held-out, and error analysis."""
    lines: list[str] = [
        "# Saathi AI/ML Benchmark Report (Curated Evaluation Sets)",
        "",
        f"- **Evaluation split**: `{split}` (curated multilingual cases)",
        f"- **Benchmark summary hash**: `{cfg.benchmark_summary_hash}`",
        "- **Methodology**:",
        "  - Identical sample comparison across all evaluated candidates (no asymmetric `live_cap`).",
        "  - Row-resampling bootstrap 95% CIs (`bootstrap_stat_ci`) recomputing the actual headline statistic (`macro_f1`, `field_f1`, `emergency_recall`, `simulated_text_1_minus_wer`, etc.) so `ci_lo <= point_estimate <= ci_hi` always holds.",
        "  - Paired bootstrap difference CIs (`paired_bootstrap_diff_ci`) for tie-breaking statistically indistinguishable offline candidates on p95 latency.",
        "  - Live-only LLM/Vision/ASR candidates are honestly marked `NOT_RUN` whenever live API keys/quota are absent — mock outputs are **never** labeled `RUN`.",
        "",
        "## Selected Approaches (`backend/app/ai/selected_config.json`)",
        "",
        "| Task | Preferred (Live) | Live Benchmarked | Configured Fallback (Offline) | Selection Rationale |",
        "|---|---|---|---|---|",
    ]
    for task_name, sel in cfg.tasks.items():
        bm_str = "Yes" if sel.benchmarked else "No (`NOT_RUN`)"
        lines.append(
            f"| `{task_name}` | `{sel.preferred_when_live}` | {bm_str} | `{sel.fallback}` | {sel.selected_reason} |"
        )

    lines.append("")
    lines.append("## Per-task results")
    lines.append("")

    for task_name, data in sorted(loaded_results.items()):
        n = data.get("n_samples", 0)
        lines.append(f"### `{task_name}` (`n={n}`)")
        if task_name == "asr" and split == "hard":
            lines.append("Offline S1/S2 are text simulations only. Live speech WER remains unmeasured.")
        if task_name == "fraud_text":
            lines.append("F_ENSEMBLE calls F2 directly and shares its safety rules.")
        lines.append("")
        lines.append(
            "| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |"
        )
        lines.append("|---|---|---|---|---|---|---|")
        for cname, m in data.get("candidates", {}).items():
            if m.get("status") != "RUN":
                lines.append(
                    f"| `{cname}` | `NOT_RUN` | — | — | — | — | {m.get('reason', 'Unavailable')} |"
                )
                continue
            diag_parts: list[str] = []
            for k in (
                "high_risk_recall",
                "false_high_risk_on_legit",
                "emergency_recall",
                "hallucination_rate",
                "missing_field_recall",
                "marathi_field_f1",
                "inconsistency_detection_recall",
                "silent_wrong_monetary_fields",
                "wrong_sign_rate",
                "false_correct_rate",
                "mean_wer",
                "mean_cer",
                "entity_accuracy",
                "language_correctness",
                "false_positive_rate",
            ):
                if k in m:
                    diag_parts.append(f"{k}={m[k]}")
            lines.append(
                f"| `{cname}` | `RUN` | {m.get('headline_name')}={m.get('headline_metric')} | "
                f"{m.get('ci_95')} | {m.get('latency_p50_ms')} | {m.get('latency_p95_ms')} | "
                f"{', '.join(diag_parts) or 'ok'} |"
            )

        # Paired bootstrap diffs if present
        pdiffs = data.get("paired_bootstrap_diffs")
        if pdiffs:
            lines.append("")
            lines.append("**Paired Bootstrap Diff 95% CIs (same rows):**")
            for pair_key, dinfo in pdiffs.items():
                sig = (
                    "significant"
                    if dinfo.get("significant")
                    else "not significant (tie-break on p95)"
                )
                lines.append(
                    f"- `{pair_key}`: diff={dinfo['diff']}, 95% CI={dinfo['ci_95']} ({sig})"
                )

        # UCI SMS held-out real-world benchmark if present
        uci = data.get("uci_sms_heldout_benchmark")
        if uci:
            lines.append("")
            lines.append(
                "**Real-World Public Held-Out Benchmark: UCI SMS Spam Collection (`n=1,115`, 20% stratified test split):**"
            )
            lines.append("")
            lines.append("| Candidate | Macro-F1 | 95% CI | Spam Recall | False Positive on Ham |")
            lines.append("|---|---|---|---|---|")
            for uc, um in uci.items():
                lines.append(
                    f"| `{uc}` | {um['macro_f1']} | {um['ci_95']} | {um['spam_recall']} | {um['false_positive_on_ham']} |"
                )

        # Blind multilingual fraud probe set (n=120) if present
        blind = data.get("blind_probe_benchmark")
        if blind:
            lines.append("")
            lines.append(
                "**Blind Multilingual Fraud Probe Set (`fraud_text_blind.jsonl`, `n=120`, held-out paraphrases across EN/HI/MR/Hinglish/Romanized-MR):**"
            )
            lines.append("")
            lines.append(
                "| Candidate | Macro-F1 | 95% CI | HIGH_RISK Recall | Emergency Recall | False HIGH on Legit | p95 (ms) |"
            )
            lines.append("|---|---|---|---|---|---|---|")
            for bc, bm in blind.items():
                lines.append(
                    f"| `{bc}` | {bm['macro_f1']} | {bm['ci_95']} | {bm['high_risk_recall']} | {bm['emergency_recall']} | {bm['false_high_risk_on_legit']} | {bm['latency_p95_ms']} |"
                )
            f_ens_b = blind.get("F_ENSEMBLE", {})
            if f_ens_b.get("by_language"):
                lang_parts = ", ".join(
                    f"`{k}`={v}" for k, v in sorted(f_ens_b["by_language"].items())
                )
                lines.append(f"- **`F_ENSEMBLE` Blind Accuracy by Language:** {lang_parts}")
            if f_ens_b.get("by_scam_type"):
                st_parts = ", ".join(
                    f"`{k}`={v}" for k, v in sorted(f_ens_b["by_scam_type"].items())
                )
                lines.append(f"- **`F_ENSEMBLE` Blind Accuracy by Scam Type:** {st_parts}")

        # Worst 10 failure examples if present
        worst = data.get("worst_failures_f_ensemble")
        if worst:
            lines.append("")
            lines.append(
                "**Worst Failure Examples (`F_ENSEMBLE`, up to 10 across hard + blind sets):**"
            )
            lines.append("")
            lines.append("| ID | Split | Lang | Gold | Pred | Text Excerpt |")
            lines.append("|---|---|---|---|---|---|")
            for wf in worst[:10]:
                safe_txt = str(wf["text"]).replace("|", "/").replace("\n", " ")
                lines.append(
                    f"| `{wf['id']}` | `{wf['split']}` | `{wf['language']}` | `{wf['gold']}` | `{wf['pred']}` | {safe_txt} |"
                )

        # Top error analysis confusions
        top_confs: list[str] = []
        for cname, m in data.get("candidates", {}).items():
            if m.get("status") == "RUN" and m.get("top_confusions"):
                c_str = ", ".join(
                    f"{c['gold']}->{c['pred']} ({c['count']})" for c in m["top_confusions"][:3]
                )
                top_confs.append(f"`{cname}`: {c_str}")
        if top_confs:
            lines.append("")
            lines.append("**Top Error Confusions:** " + "; ".join(top_confs))
        lines.append("")

    lines.extend([
        "## Interpretation limits",
        "",
        "- S1 and S2 on the hard split measure text cleanup after simulated errors. No audio is decoded. These scores and timings cannot estimate microphone or provider WER or latency.",
        "- F_ENSEMBLE is an API alias for F2 with the same rules and ML classifier. A tie supplies no evidence of improvement over F2.",
        "- Explanation and complaint scores check literal fields against structured inputs. These strict checks cover supported template order, amounts, dates, identifiers and extra digits. They do not measure factual errors in upstream extraction, paraphrase quality or statements written only in words.",
        "- Loan KFS results cover supplied text. OCR accuracy requires document images. I1 measures the team intake rules, independent of the advanced claim resolver.",
        "- These curated datasets and HTTP replays cannot establish real-world performance. NOT_RUN means no qualifying measurement.",
        "",
    ])

    md = "\n".join(lines)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "summary.md").write_text(md, encoding="utf-8")
    DOCS_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOCS_REPORT_PATH.write_text(md, encoding="utf-8")
    return md
