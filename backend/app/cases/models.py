from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, utc_now


class DemoUser(Base):
    """Fictional demo persona for Saathi simulation."""

    __tablename__ = "demo_users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    occupation: Mapped[str] = mapped_column(String(120), nullable=False)
    preferred_language: Mapped[str] = mapped_column(
        String(32), nullable=False, default="hinglish"
    )
    avg_daily_earnings_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    weekly_earnings_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    upcoming_emi_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    # Compatibility for existing demo databases only. Never used as a balance or projection.
    legacy_demo_amount_paise: Mapped[int] = mapped_column("cash_before_emi_paise", Integer, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    cases: Mapped[list["Case"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Case(Base):
    """Unified case record across loan, insurance, and fraud modules."""

    __tablename__ = "cases"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("demo_users.id", ondelete="CASCADE"), nullable=False
    )
    module_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(48), nullable=False)
    ticket_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    amount_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(
        String(128), unique=True, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped["DemoUser"] = relationship(back_populates="cases")
    timeline_events: Mapped[list["CaseTimelineEvent"]] = relationship(
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseTimelineEvent.created_at",
    )


class CaseTimelineEvent(Base):
    """Chronological audit/timeline event for a case."""

    __tablename__ = "case_timeline_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    case_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    case: Mapped["Case"] = relationship(back_populates="timeline_events")
