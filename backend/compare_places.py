"""Run paired text-only location evaluation. No speech or question generation."""
import asyncio
import json
import sys
import unicodedata
from contextlib import nullcontext
from unittest.mock import patch
import compare_text as bench
from app import harness, groq, pretrained


def norm(s):
    return unicodedata.normalize("NFC", " ".join((s or "").casefold().split()))


def report(rows):
    for language in ["all", *dict.fromkeys(r["language"] for r in rows)]:
        group = [r for r in rows if language in ("all", r["language"])]
        for mode in ("adaptive", "resolver", "pretrained", "first_span"):
            correct = sum(bool(r["location"]) and norm(r[mode]) == norm(r["location"]) for r in group)
            predicted = sum(bool(r[mode]) for r in group)
            total = sum(bool(r["location"]) for r in group)
            blanks = sum(not r["location"] and not r[mode] for r in group)
            print(language, mode, correct, predicted, total, blanks, round(200*correct/(predicted+total),1))
    print("Groq fallbacks", sum(r["adaptive_route"] == "provider_unavailable_local_only" for r in rows))


async def cached(messages, tools):
    try:
        return await bench.proposal(messages, tools)
    except RuntimeError as error:
        if "--allow-local" in sys.argv and str(error).startswith("Missing saved proposal"):
            raise groq.ProviderError("provider_unavailable") from error
        raise


async def run():
    version = "v2" if "--v2" in sys.argv else "v1"
    source = bench.root / "evaluation" / f"places_{version}.jsonl"
    rows = [json.loads(line) for line in source.read_text(encoding="utf8").splitlines()]
    output = bench.cache / f"places-{version}-pretrained.json"
    previous = {}
    if "--replay-spans" in sys.argv:
        previous = {(r["language"],r["text"]): (r["model"],r["spans"])
                    for r in json.loads(output.read_text(encoding="utf8"))}
    modes = ["adaptive"] if "--baseline" in sys.argv else ["adaptive", "resolver", "pretrained"]
    with patch.object(groq, "interpret", cached), patch.object(
        harness.sarvam, "_post", side_effect=AssertionError("Sarvam disabled")
    ):
        for row in rows:
            for mode in modes:
                context = nullcontext()
                if mode == "pretrained" and previous:
                    context = patch.object(pretrained, "detect", return_value=previous[row["language"],row["text"]])
                with context:
                    data = await harness.turn(harness.blank(row["language"], mode),
                        harness.Message(text=row["text"]), paid=True, plan_questions=False)
                row[mode] = data["fields"].get("location")
                row[mode+"_route"] = data["routing_reason"]
                row["groq_model"] = bench.model
                row["calls"] = data["provider_calls"]
                if mode == "pretrained":
                    row["model"] = data["ner_model"]
                    row["spans"] = data["location_candidates"]
                    row["first_span"] = next(iter(row["spans"]), None)
                    assert row["model"], row["id"]
                    assert row["adaptive_route"] == row["pretrained_route"] == row["resolver_route"]
            print(row["id"], bench.attempts, flush=True)
    (bench.cache / (f"places-{version}-"+modes[-1]+".json")).write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")
    if len(modes) > 1:
        report(rows)


if __name__ == "__main__":
    asyncio.run(run())
