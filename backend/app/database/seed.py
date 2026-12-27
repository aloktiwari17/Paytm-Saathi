from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cases.models import Case, CaseTimelineEvent, DemoUser

DEMO_USER_ID = "demo-ramesh-kumar"


def seed_demo_data(db: Session) -> bool:
    """Idempotently seed the Ramesh Kumar demo persona and sample records.

    Returns True if initial seed was inserted, False if already present.
    """
    existing = db.get(DemoUser, DEMO_USER_ID)
    if existing is not None:
        return False

    ramesh = DemoUser(
        id=DEMO_USER_ID,
        name="Ramesh Kumar",
        age=32,
        location="Mumbai",
        occupation="Delivery partner",
        preferred_language="hinglish",
        avg_daily_earnings_paise=85000,   # INR 850
        weekly_earnings_paise=595000,     # INR 5,950
        upcoming_emi_paise=270000,        # INR 2,700
        legacy_demo_amount_paise=340000,     # INR 3,400
        is_simulated=True,
    )
    db.add(ramesh)

    sample_cases = [
        Case(
            id="case-loan-001",
            user_id=DEMO_USER_ID,
            module_type="loan",
            title="Two-Wheeler Working Capital Loan Offer (Simulated)",
            summary="Fictional KFS review: INR 25,000 principal, INR 2,700 monthly EMI.",
            status="REVIEW_PENDING",
            ticket_ref="SAATHI-LON-1001",
            amount_paise=2500000,  # INR 25,000
            is_simulated=True,
            revision=1,
            idempotency_key="seed-loan-001",
        ),
        Case(
            id="case-ins-001",
            user_id=DEMO_USER_ID,
            module_type="insurance",
            title="Minor Road Slippage Accident Claim (Simulated)",
            summary="Synthetic delivery shift accident draft awaiting document checklist.",
            status="DRAFT",
            ticket_ref="SAATHI-INS-2001",
            amount_paise=420000,  # INR 4,200
            is_simulated=True,
            revision=1,
            idempotency_key="seed-ins-001",
        ),
        Case(
            id="case-frd-001",
            user_id=DEMO_USER_ID,
            module_type="fraud",
            title="Fake Delivery Bonus UPI Collect Alert (Simulated)",
            summary="Simulated report for deceptive QR/UPI collect request.",
            status="SUBMITTED_SIMULATED",
            ticket_ref="SAATHI-FRD-3001",
            amount_paise=150000,  # INR 1,500
            is_simulated=True,
            revision=1,
            idempotency_key="seed-frd-001",
        ),
    ]
    db.add_all(sample_cases)

    sample_events = [
        CaseTimelineEvent(
            id="evt-loan-001",
            case_id="case-loan-001",
            event_type="KFS_LOADED",
            description="Sample fictional Key Facts Statement loaded for comprehension.",
            is_simulated=True,
        ),
        CaseTimelineEvent(
            id="evt-ins-001",
            case_id="case-ins-001",
            event_type="CLAIM_DRAFT_CREATED",
            description="Simulated accident claim draft created for Ramesh Kumar.",
            is_simulated=True,
        ),
        CaseTimelineEvent(
            id="evt-frd-001",
            case_id="case-frd-001",
            event_type="COMPLAINT_SUBMITTED_SIMULATED",
            description="Simulated fraud complaint registered with reference SAATHI-FRD-3001.",
            is_simulated=True,
        ),
    ]
    db.add_all(sample_events)
    db.commit()
    return True


def reset_demo_data(db: Session) -> DemoUser:
    """Controlled Reset Demo: removes demo user & cascades, then re-seeds."""
    existing_users = db.scalars(
        select(DemoUser).where(DemoUser.id == DEMO_USER_ID)
    ).all()
    for user in existing_users:
        db.delete(user)
    db.commit()

    seed_demo_data(db)
    user = db.get(DemoUser, DEMO_USER_ID)
    assert user is not None
    return user
