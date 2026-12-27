"""Keep local test runs out of the developer's databases and provider accounts."""
import os
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory


_data = TemporaryDirectory(prefix="saathi-tests-", ignore_cleanup_errors=True)
for key in ("DATABASE_URL", "TEAM_DATABASE_URL"):
    os.environ[key] = "sqlite:///" + (Path(_data.name) / f"{key}.db").as_posix()
os.environ["JWT_SECRET"] = token_urlsafe(48)
os.environ["AI_PROVIDER_MODE"] = os.environ["SPEECH_PROVIDER_MODE"] = "mock"
os.environ["SAATHI_FCM_CREDENTIALS"] = ""
if os.environ.get("RUN_LIVE_TESTS") != "1":
    for key in ("GROQ_API_KEY", "SARVAM_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        os.environ[key] = ""


def pytest_sessionfinish(session, exitstatus):
    from app import store
    from app.database.session import engine

    if store._engine is not None:
        store._engine.dispose()
    engine.dispose()
    _data.cleanup()
