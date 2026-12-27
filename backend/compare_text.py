"""Paired text-only comparison. Reuse identical Groq proposals across modes."""
import asyncio, json, os, sys, hashlib
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch
from dotenv import load_dotenv
from evaluate import score, metrics, normalized
from app import harness, groq

root = Path(__file__).parent
load_dotenv(root / ".env")
model = os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b"
cache = root / ".eval-cache"
cache.mkdir(exist_ok=True)
modes = ["ner", "hybrid", "llm", "field_hybrid"]
holdout = "--holdout" in sys.argv
fresh = "--unseen" in sys.argv or holdout
if fresh and "--baseline" not in sys.argv:
    modes.append("adaptive")
original = groq.interpret
attempts = 0

async def proposal(messages, tools):
    global attempts
    digest = hashlib.sha256(json.dumps([model,messages,tools]).encode()).hexdigest()
    path = cache / (digest+".json")
    if path.exists():
        saved = json.loads(path.read_text())
        if "error" in saved:
            raise groq.ProviderError(saved["error"])
        return saved
    if "--groq" not in sys.argv:
        raise RuntimeError("Missing saved proposal. Supply --groq for paid calls.")
    for delay in (0, 12, 30):
        if attempts >= 44:
            raise RuntimeError("Groq budget reached")
        await asyncio.sleep(delay)
        attempts += 1
        try:
            result = await original(messages, tools)
        except groq.ProviderError as error:
            print(error.code, flush=True)
            if error.code == "provider_invalid_input":
                path.write_text(json.dumps({"error":error.code}))
                raise
            if error.code not in ("provider_rate_limited","provider_timeout","provider_invalid_response","provider_unavailable"):
                raise
            continue
        path.write_text(json.dumps(result))
        return result
    raise RuntimeError("No valid proposal")

async def run():
    rows = []
    for file in (("holdout.jsonl" if holdout else "unseen_v1.jsonl",) if fresh else ("fixtures.jsonl","challenge.jsonl")):
        path = root / "evaluation" / file
        if path.exists():
            rows.extend(json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line.strip())
    totals = defaultdict(Counter)
    with patch.object(groq,"interpret",proposal), patch.object(harness.sarvam, "_post", side_effect=AssertionError("Sarvam disabled")):
        for case in rows:
            results = {}
            for mode in modes:
                try:
                    data = await harness.turn(harness.blank(case["language"], mode), harness.Message(text=case["text"]), paid=True, plan_questions=False)
                except groq.ProviderError as error:
                    if error.code not in ("provider_invalid_input","invalid_proposal"):
                        raise
                    data = dict(fields={},provider_calls=1,conflicts=[],routing_reason="failed")
                case.setdefault("routes",{})[mode] = data["routing_reason"]
                fields = data["fields"]
                results[mode] = fields
                counts = score(case["fields"],fields)
                counts["calls"] = data["provider_calls"]
                counts["failed"] = int(data["routing_reason"]=="failed")
                counts["fallback"] = int(data["routing_reason"]=="provider_unavailable_local_only")
                counts["empty_ok"] = int(not fields and not case["fields"] and not counts["failed"])
                counts["date_conflict"] = int(case.get("ambiguous",case["id"]=="hi-2") and "incident_date" in data["conflicts"] and "incident_date" not in fields)
                for name in ("incident_date","incident_time","medical_expense","location"):
                    if name in case["fields"]:
                        counts[name+"_n"] += 1
                        counts[name] += normalized(name, fields.get(name,"")) == normalized(name,case["fields"][name])
                for group in ("all",case["language"]):
                    totals[group,mode].update(counts)
            print(case["id"],attempts,flush=True)
            case["outputs"] = results
    (cache / ("holdout.json" if holdout else "unseen.json" if fresh else "comparison.json")).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    for key,c in totals.items():
        print(*key,round(metrics(c)["f1"]*100,1),dict(c))

if __name__=="__main__":
    asyncio.run(run())
