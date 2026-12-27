"""Score synthetic incident extraction. Run from backend/ with python evaluate.py.

Compare all modes with --modes ner hybrid llm --allow-paid --max-calls 24.
The global cap counts attempted Groq interpretations, including failures.
Results go to stdout only. No app database, real messages or audio are used.
"""

import argparse
import asyncio
import json
import math
import os
import unicodedata
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from dotenv import load_dotenv

from app import groq, harness

ROOT = Path(__file__).resolve().parent


def normalized(key, value):
    text = unicodedata.normalize("NFC", " ".join(value.casefold().split()))
    if key == "medical_expense":
        try:
            return Decimal(text)
        except InvalidOperation:
            return text
    return text.strip(" .,!?।")


def score(expected, actual):
    """Micro counts. Wrong values count as both a false positive and a miss."""
    actual = {key: value for key, value in actual.items() if value.strip()}
    hits = sum(
        normalized(key, expected[key]) == normalized(key, actual[key])
        for key in expected.keys() & actual.keys()
    )
    return Counter(
        tp=hits, fp=len(actual) - hits, fn=len(expected) - hits,
        extra=len(actual.keys() - expected.keys()),
        wrong=len(actual.keys() & expected.keys()) - hits,
    )


def metrics(counts):
    hits = counts["tp"]
    predicted = hits + counts["fp"]
    gold = hits + counts["fn"]
    return {
        "precision": hits / predicted if predicted else 0,
        "recall": hits / gold if gold else 0,
        "f1": 2 * hits / (predicted + gold) if predicted + gold else 0,
        "hallucinated_fields": counts["extra"],
        "hallucination_rate": counts["extra"] / predicted if predicted else 0,
        "wrong_values": counts["wrong"],
        "predicted_fields": predicted,
        "reference_fields": gold,
    }


class BudgetExceeded(Exception):
    pass


async def evaluate(modes, limit, *, paid=False):
    cases = [json.loads(line) for line in
             (ROOT / "evaluation/fixtures.jsonl").read_text(encoding="utf-8").splitlines()
             if line.strip()]
    if not cases or len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Require nonempty fixtures with distinct IDs")
    reports = {}
    calls = 0
    interpret = groq.interpret

    async def metered(*args, **kwargs):
        nonlocal calls
        if not paid or mode == "ner" or calls >= limit:
            raise BudgetExceeded
        calls += 1
        return await interpret(*args, **kwargs)

    with patch.object(groq, "interpret", metered):
        for mode in modes:
            initial = calls
            times, errors = [], {}
            counts = Counter()
            for case in cases:
                before = calls
                start = perf_counter()
                try:
                    result = await harness.turn(
                        harness.blank(case["language"], mode),
                        harness.Message(text=case["text"]),
                        paid=paid,
                    )
                    elapsed = (perf_counter() - start) * 1000
                    if result["provider_calls"] != calls - before:
                        raise RuntimeError("Provider accounting mismatch")
                    if result.get("routing_reason") == "provider_unavailable_local_only":
                        errors[case["id"]] = "provider_unavailable_local_only"
                        continue
                    counts.update(score(case["fields"], result["fields"]))
                    times.append(elapsed)
                except BudgetExceeded:
                    errors[case["id"]] = "offline_violation" if mode == "ner" else "cap_reached"
                    break
                except Exception as exc:
                    errors[case["id"]] = type(exc).__name__
                    if not isinstance(exc, groq.ProviderError):
                        break
            times.sort()
            reports[mode] = {
                "completed": len(times), "errors": errors, "provider_calls": calls - initial,
                "latency_ms": {
                    f"p{p}": round(times[math.ceil(len(times) * p / 100) - 1], 2) if times else None
                    for p in (50, 95)
                },
                **metrics(counts),
            }
    complete = all(r["completed"] == len(cases) for r in reports.values())
    ranking = None
    if complete and len(modes) > 1:
        ranking = sorted(modes, key=lambda m: (
            -reports[m]["f1"], reports[m]["hallucination_rate"],
            reports[m]["provider_calls"], reports[m]["latency_ms"]["p95"],
        ))
    print(json.dumps({
        "fixtures": len(cases), "complete": complete, "provider_calls": calls,
        "scoring": "Micro field F1 on normalized exact spans. Hallucinations count keys absent from references. Latency covers successful turns.",
        "ranking_order": "Higher F1, then fewer hallucinations by rate, fewer calls, lower p95.",
        "ranking": ranking, "results": reports,
    }, indent=2))
    return 0 if complete else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modes", nargs="+", choices=["ner", "hybrid", "llm"], default=["ner"])
    parser.add_argument("--allow-paid", action="store_true")
    parser.add_argument("--max-calls", type=int, default=0)
    args = parser.parse_args()
    if len(set(args.modes)) != len(args.modes):
        parser.error("Specify each mode once")
    if set(args.modes) - {"ner"}:
        if not args.allow_paid or args.max_calls <= 0:
            parser.error("Hybrid and LLM require --allow-paid and positive --max-calls")
        load_dotenv(ROOT / ".env")
        if not os.getenv("GROQ_API_KEY", "").strip():
            parser.error("Missing backend GROQ_API_KEY")
    return asyncio.run(evaluate(args.modes, args.max_calls, paid=args.allow_paid))


if __name__ == "__main__":
    raise SystemExit(main())
