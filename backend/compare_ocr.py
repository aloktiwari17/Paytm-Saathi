"""Compare local OCR and task-level extraction on identical synthetic images."""
import json
import re
import statistics
import time
import unicodedata
from pathlib import Path

from PIL import Image
from rapidfuzz.distance import Levenshtein
from app.ai.ocr import recognize, UnreadableImage
from app.ai.loan.kfs import _preprocess_image_for_ocr, extract_kfs_k1_rules
from app.ai.fraud.analyze import analyze_fraud_f1_rules
from app.ai.safety.redact import redact_sensitive_text

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".eval-cache" / "ocr"


def tokens(value):
    return "".join(c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
                   for c in unicodedata.normalize("NFC", value.casefold())).split()


def risk(text, lang):
    return analyze_fraud_f1_rules(redact_sensitive_text(text).text, lang)["risk_tier"].value


def measure(engine, case, quality, idx):
    lang, domain, original = case
    with Image.open(CACHE / f"{idx}-{quality}.png") as image:
        image.load()
        start = time.perf_counter()
        try:
            text, label = recognize(_preprocess_image_for_ocr(image) if domain == "loan" else image,
                                    lang, engine)
        except UnreadableImage:
            text, label = "", engine
        ms = round((time.perf_counter() - start)*1000)
    expected, actual = tokens(original), tokens(text)
    row = dict(engine=engine, label=label, lang=lang, domain=domain, case=idx, quality=quality,
               ms=ms, text=text, edits=Levenshtein.distance(expected,actual), words=len(expected),
               numbers=re.findall(r"\d+",original)==re.findall(r"\d+",text))
    if domain == "loan":
        p, apr, months, emi, fee = map(int,re.findall(r"\d+", original))
        values = dict(principal_paise=p*100, tenure_months=months, emi_paise=emi*100,
                      processing_fee_paise=fee*100, apr_pct=apr)
        fields = extract_kfs_k1_rules(text, source="ocr")[0]
        row["correct"] = sum(getattr(fields,k).value==v for k,v in values.items())
        row["fields"] = {k:getattr(fields,k).value for k in values}
    else:
        row["reference_risk"] = risk(original,lang)
        row["risk"] = risk(text,lang) if text else None
        row["correct"] = int(row["risk"] == row["reference_risk"])
    return row


def report(rows):
    for engine in ("tesseract","paddle"):
        data = [r for r in rows if r["engine"] == engine]
        for key in ("all","fraud","loan","en","hi","mr","hinglish","small","clean"):
            sample = [r for r in data if key in ("all",r["domain"],r["quality"]) or
                      (key == r["lang"] and r["domain"]=="fraud")]
            wer = 100*sum(r["edits"] for r in sample)/sum(r["words"] for r in sample)
            print(engine,key,len(sample),"WER",round(wer,1),"median ms",statistics.median(r["ms"] for r in sample),
                  "digits",sum(r["numbers"] for r in sample),"task",sum(r["correct"] for r in sample))


if __name__ == "__main__":
    cases = json.loads((ROOT/"evaluation"/"ocr_cases.json").read_text(encoding="utf8"))
    rows = []
    for engine in ("tesseract","paddle"):
        for idx, case in enumerate(cases):
            for quality in ("clean","small"):
                rows.append(measure(engine,case,quality,idx))
            print(engine, idx, flush=True)
    (CACHE/"predictions.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
    report(rows)
