#!/usr/bin/env python3
"""Dump real FastAPI TestClient JSON responses into frontend/test/ai_services/fixtures/.

Used to keep Dart model parsing tests grounded in actual backend responses.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
FIXTURES_DIR = REPO_ROOT / "frontend" / "test" / "ai_services" / "fixtures"

sys.path.insert(0, str(BACKEND_DIR))
os.environ.setdefault("AI_PROVIDER_MODE", "mock")
os.environ.setdefault("SPEECH_PROVIDER_MODE", "mock")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def dump_all() -> list[Path]:
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
    client = TestClient(app)
    cases: list[tuple[str, str, str, dict | None]] = [
        ("capabilities.json", "GET", "/api/v1/ai/capabilities", None),
        (
            "intent_route.json",
            "POST",
            "/api/v1/ai/intent/route",
            {
                "utterance": "Bhai Rapido ka bonus aaya hai, QR scan karo paisa milega",
                "language": "auto",
            },
        ),
        (
            "fraud_analyze_high_risk.json",
            "POST",
            "/api/v1/ai/fraud/analyze",
            {
                "text": "Bhai Rapido ka bonus aaya hai, QR scan karo paisa milega",
                "language": "hinglish",
                "source": "typed",
            },
        ),
        (
            "fraud_analyze_legit.json",
            "POST",
            "/api/v1/ai/fraud/analyze",
            {
                "text": "Axis Bank Safety Tip: Never scan a QR code or enter your UPI PIN to receive money.",
                "language": "en",
                "source": "typed",
            },
        ),
        (
            "fraud_emergency_content.json",
            "GET",
            "/api/v1/ai/fraud/emergency-content?language=hinglish",
            None,
        ),
        ("fraud_quiz.json", "GET", "/api/v1/ai/fraud/quiz?language=hinglish", None),
        (
            "loan_whatif.json",
            "POST",
            "/api/v1/ai/loan/whatif",
            {
                "utterance": "Agar barish se 3 din kaam band raha toh EMI bhar paunga kya?",
                "language": "hinglish",
                "avg_daily_earnings_paise": 85000,
                "weekly_earnings_paise": 595000,
                "upcoming_emi_paise": 270000,
                "cash_before_emi_paise": 340000,
            },
        ),
        (
            "loan_teachback_grade.json",
            "POST",
            "/api/v1/ai/loan/teachback/grade",
            {
                "user_answer": "Har mahine 2700 rupaye EMI bharna hai aur late fee 500 hai",
                "expected_items": [
                    {
                        "item_id": "emi",
                        "field": "emi_paise",
                        "prompt": "Har mahine EMI kitni hai?",
                        "expected_value": 270000,
                        "tolerance_pct": 5.0,
                    },
                ],
                "language": "hinglish",
            },
        ),
        (
            "insurance_intake.json",
            "POST",
            "/api/v1/ai/insurance/intake",
            {
                "utterance": "Kal shaam 7 baje Andheri mein Zomato delivery karte waqt bike slip ho gayi, pair mein chot lagi",
                "language": "hinglish",
                "turn_index": 0,
                "source": "typed",
            },
        ),
        (
            "twin_impact.json",
            "POST",
            "/api/v1/ai/twin/impact",
            {
                "user_consented": True,
                "fraud_loss_paise": 150000,
                "accident_downtime_days": 2,
                "savings_buffer_paise": 340000,
                "language": "hinglish",
            },
        ),
    ]

    written: list[Path] = []
    for filename, method, path, payload in cases:
        resp = client.get(path) if method == "GET" else client.post(path, json=payload)
        assert resp.status_code == 200, f"{method} {path} returned {resp.status_code}: {resp.text}"
        out_path = FIXTURES_DIR / filename
        out_path.write_text(
            json.dumps(resp.json(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        written.append(out_path)
    return written


if __name__ == "__main__":
    paths = dump_all()
    print(f"Dumped {len(paths)} real backend fixtures to {FIXTURES_DIR}")
