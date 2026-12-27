from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.database.base import Base

settings = get_settings()

connect_args = (
    {"check_same_thread": False} if settings.team_database_url.startswith("sqlite") else {}
)

engine = create_engine(
    settings.team_database_url,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all registered SQLAlchemy tables."""
    # Import models so Base.metadata is populated before create_all.
    import app.cases.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
