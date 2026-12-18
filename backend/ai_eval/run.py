from __future__ import annotations

import argparse
import asyncio
import json

from ai_eval.runner import run_tasks


def main() -> None:
    parser = argparse.ArgumentParser(description="Saathi AI/ML Benchmark Runner")
    parser.add_argument(
        "--task",
        default="all",
        choices=[
            "asr",
            "intent",
            "kfs",
            "whatif",
            "teachback",
            "explain",
            "insurance",
            "fraud_text",
            "fraud_screenshot",
            "complaint_extract",
            "complaint_draft",
            "emergency",
            "all",
        ],
    )
    parser.add_argument("--split", default="test", choices=["dev", "test"])
    parser.add_argument("--providers", default="auto", choices=["auto", "offline"])
    parser.add_argument("--max-cost-usd", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    results = asyncio.run(run_tasks(args.task, args.split, args.providers, args.seed))
    summary = {
        t: {
            cand: {
                "status": m.get("status"),
                "headline": m.get("headline_metric"),
                "p95_ms": m.get("latency_p95_ms"),
            }
            for cand, m in data["candidates"].items()
        }
        for t, data in results.items()
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
