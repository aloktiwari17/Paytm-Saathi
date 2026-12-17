from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import DeclarativeBase

IST = timezone(timedelta(hours=5, minutes=30))


def utc_now() -> datetime:
    """Return current UTC timestamp."""
    return datetime.now(timezone.utc)


def to_ist_iso(dt: datetime | None) -> str | None:
    """Format a datetime in Indian Standard Time (+05:30) ISO-8601."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).isoformat()


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base."""

    pass
