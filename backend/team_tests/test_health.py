from sqlalchemy import func, select

from app.cases.models import Case, DemoUser
from app.database.seed import DEMO_USER_ID, seed_demo_data


def test_health_endpoint(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["version"] == "0.1.0"
    assert data["ai_provider_mode"] == "mock"
    assert data["speech_provider_mode"] == "mock"
    assert data["timestamp_ist"].endswith("+05:30")


def test_seed_is_idempotent(db_session):
    # Second seed call should be a no-op
    inserted = seed_demo_data(db_session)
    assert inserted is False

    user_count = db_session.scalar(select(func.count()).select_from(DemoUser))
    case_count = db_session.scalar(select(func.count()).select_from(Case))
    assert user_count == 1
    assert case_count == 3


def test_demo_persona_and_reset(client, db_session):
    res = client.get("/api/v1/demo/persona")
    assert res.status_code == 200
    persona = res.json()
    assert persona["name"] == "Ramesh Kumar"
    assert persona["avg_daily_earnings_paise"] == 85000
    assert persona["upcoming_emi_paise"] == 270000
    assert persona["cash_before_emi_paise"] == 340000
    assert persona["is_simulated"] is True
    assert len(persona["sample_cases"]) == 3

    # Mutate status and verify reset restores it cleanly
    user = db_session.get(DemoUser, DEMO_USER_ID)
    user.name = "Modified Name"
    db_session.commit()

    reset_res = client.post("/api/v1/demo/persona/reset")
    assert reset_res.status_code == 200
    assert reset_res.json()["name"] == "Ramesh Kumar"
    assert len(reset_res.json()["sample_cases"]) == 3
