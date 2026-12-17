from __future__ import annotations

from pathlib import Path
from typing import Any

from ai_eval.runner import RESULTS_DIR
from app.ai.schemas.common import SelectedConfig

DOCS_REPORT_PATH = Path(__file__).resolve().parents[2] / "docs" / "ai-benchmark-report.md"


def generate_benchmark_report(
    results: dict[str, dict[str, Any]],
    selected_cfg: SelectedConfig,
    *,
    split: str = "test",
) -> None:
    """Write docs/ai-benchmark-report.md and ai_eval/results/summary.md from real benchmark JSONs."""
    lines: list[str] = [
        "# Saathi AI/ML Benchmark Report",
        "",
        f"- **Split:** `{split}` (dev tuned on 40%, final metrics reported on held-out 60% test)",
        f"- **Benchmark Summary Hash:** `{selected_cfg.benchmark_summary_hash}`",
        "- **Reproduce Command:** `cd backend && python3 -m ai_eval.run --task all --split test --providers auto --max-cost-usd 1.0 --seed 42 && python3 -m ai_eval.select`",
        "",
        "## Selected Approaches (`selected_config.json`)",
        "",
        "| Task | Preferred (Live) | Fallback (Offline/Degraded) | Selection Justification |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for task, sel in selected_cfg.tasks.items():
        lines.append(
            f"| `{task}` | `{sel.preferred_when_live}` | `{sel.fallback}` | {sel.selected_reason} |"
        )
    lines.append("")

    for task, data in sorted(results.items()):
        lines.append(f"## Task: `{task}` (n={data.get('n_samples', 0)})")
        lines.append("")
        lines.append(
            "| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |"
        )
        lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for cand, m in data.get("candidates", {}).items():
            if m.get("status") != "RUN":
                lines.append(
                    f"| `{cand}` | `NOT_RUN` | — | — | — | — | — | {m.get('reason', 'Skipped')} |"
                )
                continue
            ci = m.get("ci_95")
            ci_str = f"[{ci[0]:.4f}, {ci[1]:.4f}]" if isinstance(ci, list) and len(ci) == 2 else "—"
            extras: list[str] = []
            for k in (
                "high_risk_recall",
                "false_high_risk_on_legit",
                "emergency_recall",
                "auth_vs_deception_accuracy",
                "hallucination_rate",
                "missing_field_recall",
                "avg_turns",
                "completion_within_3_turns",
                "silent_wrong_monetary_fields",
                "inconsistency_detection_rate",
                "wrong_sign_rate",
                "false_correct_rate",
                "avg_ocr_cer",
                "avg_wer",
                "template_fallback_rate",
            ):
                if k in m:
                    extras.append(f"{k}={m[k]}")
            lines.append(
                f"| `{cand}` | `RUN` | {m.get('headline_name')}={m.get('headline_metric')} | "
                f"{ci_str} | {m.get('latency_p50_ms', 0)} | {m.get('latency_p95_ms', 0)} | "
                f"{m.get('schema_validity', 1.0)} | {', '.join(extras[:4])} |"
            )

        # Per-language breakdown for the selected/first RUN candidate
        sel = selected_cfg.tasks.get(task)
        chosen_cand = sel.preferred_when_live if sel else ""
        chosen_m = data.get("candidates", {}).get(chosen_cand)
        if not chosen_m or chosen_m.get("status") != "RUN":
            chosen_m = next((v for v in data.get("candidates", {}).values() if v.get("status") == "RUN"), None)
        if chosen_m and chosen_m.get("per_language"):
            lines.append("")
            lang_parts = ", ".join(f"`{k}`: {v}" for k, v in chosen_m["per_language"].items())
            lines.append(f"**Per-language breakdown (`{chosen_cand}`):** {lang_parts}")
        if chosen_m and chosen_m.get("top_errors"):
            errs = "; ".join(
                f"{e['gold']}→{e['pred']} ({e['count']})" for e in chosen_m["top_errors"][:3]
            )
            lines.append(f"**Top error modes:** {errs}")
        lines.append("")

    content = "\n".join(lines)
    DOCS_REPORT_PATH.write_text(content, encoding="utf-8")
    (RESULTS_DIR / "summary.md").write_text(content, encoding="utf-8")
