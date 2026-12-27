"""Shared Saathi API for insurance, loan comprehension and fraud simulations."""
import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.engine import make_url

from app.ai.router import build_ai_router
from app.cases.models import DemoUser
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.database.base import to_ist_iso, utc_now
from app.database.seed import DEMO_USER_ID, reset_demo_data, seed_demo_data
from app.database.session import SessionLocal, get_db, init_db
from app.services.ai.base import AIProvider, AIProviderUnavailableError, SpeechProvider
from app.services.ai.factory import create_ai_provider, create_speech_provider
from . import auth, claim_routes, harness, insurance, sarvam, speech_routes, store, tickets, loans, workflows, context_tools, decisions


load_dotenv(Path(__file__).resolve().parents[1] / ".env")
load_dotenv(Path(__file__).resolve().parents[1] / ".env.evidence")


class HealthResponse(BaseModel):
    simulation: bool = True
    groq_configured: bool
    sarvam_configured: bool
    status: str
    database: str
    version: str
    ai_provider_mode: str
    speech_provider_mode: str
    timestamp_ist: str


class DemoCaseFixture(BaseModel):
    id: str
    module_type: str
    title: str
    summary: str
    status: str
    ticket_ref: str
    amount_paise: int | None
    is_simulated: bool


class DemoPersonaResponse(BaseModel):
    id: str
    name: str
    age: int
    location: str
    occupation: str
    preferred_language: str
    avg_daily_earnings_paise: int
    weekly_earnings_paise: int
    upcoming_emi_paise: int
    is_simulated: bool
    sample_cases: list[DemoCaseFixture]


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth.secret()
    team = make_url(get_settings().team_database_url)
    claims = make_url(os.getenv("DATABASE_URL") or f"sqlite:///{Path(__file__).resolve().parents[1] / 'saathi.db'}")
    if (team.get_backend_name() == "sqlite" and team.database and claims.database
            and team.database != ":memory:" and Path(team.database).resolve() == Path(claims.database).resolve()):
        raise RuntimeError("TEAM_DATABASE_URL and DATABASE_URL must point to separate SQLite files")
    store.init_db()
    init_db()
    with SessionLocal() as db:
        seed_demo_data(db)
    await asyncio.to_thread(tickets.escalate_due)
    from . import push
    delivery = asyncio.create_task(push.monitor())
    task = asyncio.create_task(tickets.monitor())
    try:
        yield
    finally:
        task.cancel()
        delivery.cancel()
        await asyncio.gather(task, delivery, return_exceptions=True)


def create_app(
    *,
    settings: Settings | None = None,
    ai_provider: AIProvider | None = None,
    speech_provider: SpeechProvider | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="Simulated insurance, fraud and loan workflows. For claims, obtain a demo token from /auth/demo.",
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list + list(filter(None, os.getenv("CLIENT_ORIGINS", "").split(","))),
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    from .coaching import router as coaching_router
    app.include_router(coaching_router, prefix=settings.api_v1_prefix)
    app.add_exception_handler(KeyError, missing)
    app.add_exception_handler(ValueError, invalid)
    app.add_exception_handler(sarvam.ProviderError, unavailable)
    app.middleware("http")(limits)
    from . import evidence, push
    for module in (push, evidence, auth, harness, speech_routes, claim_routes, tickets, loans, workflows, context_tools, decisions):
        app.include_router(module.router, prefix=settings.api_v1_prefix)

    ai_provider = ai_provider or create_ai_provider(settings)
    speech_provider = speech_provider or create_speech_provider(settings)

    app.include_router(
        build_ai_router(ai_provider, speech_provider, settings, app),
        prefix=settings.api_v1_prefix,
    )

    @app.get("/health", response_model=HealthResponse)
    @app.get(f"{settings.api_v1_prefix}/health", response_model=HealthResponse)
    async def health_check(
        db: Session = Depends(get_db),
        cfg: Settings = Depends(get_settings),
    ) -> HealthResponse:
        db_status = "connected"
        try:
            db.execute(text("SELECT 1"))
        except Exception:
            db_status = "disconnected"

        ai_meta = ai_provider.metadata()
        speech_meta = speech_provider.metadata()
        return HealthResponse(
            groq_configured=bool(os.getenv("GROQ_API_KEY")),
            sarvam_configured=bool(os.getenv("SARVAM_API_KEY")),
            status="ok" if db_status == "connected" else "degraded",
            database=db_status,
            version=cfg.app_version,
            ai_provider_mode="mock" if ai_meta.is_mock else cfg.ai_provider_mode,
            speech_provider_mode=(
                "mock" if speech_meta.is_mock else cfg.speech_provider_mode
            ),
            timestamp_ist=to_ist_iso(utc_now()) or "",
        )

    @app.get(
        f"{settings.api_v1_prefix}/demo/persona",
        response_model=DemoPersonaResponse,
    )
    def get_demo_persona(db: Session = Depends(get_db)) -> DemoPersonaResponse:
        user = db.get(DemoUser, DEMO_USER_ID)
        if user is None:
            seed_demo_data(db)
            user = db.get(DemoUser, DEMO_USER_ID)
        assert user is not None
        return _to_persona_response(user)

    @app.post(
        f"{settings.api_v1_prefix}/demo/persona/reset",
        response_model=DemoPersonaResponse,
    )
    def reset_demo(db: Session = Depends(get_db)) -> DemoPersonaResponse:
        user = reset_demo_data(db)
        return _to_persona_response(user)


    @app.exception_handler(AIProviderUnavailableError)
    async def _ai_provider_unavailable_handler(_request: Request, exc: AIProviderUnavailableError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "code": "PROVIDER_UNAVAILABLE",
                    "provider": exc.provider,
                    "message": exc.message,
                    "retryable": exc.retryable,
                }
            },
        )

    return app


def _to_persona_response(user: DemoUser) -> DemoPersonaResponse:
    return DemoPersonaResponse(
        id=user.id,
        name=user.name,
        age=user.age,
        location=user.location,
        occupation=user.occupation,
        preferred_language=user.preferred_language,
        avg_daily_earnings_paise=user.avg_daily_earnings_paise,
        weekly_earnings_paise=user.weekly_earnings_paise,
        upcoming_emi_paise=user.upcoming_emi_paise,
        is_simulated=user.is_simulated,
        sample_cases=[
            DemoCaseFixture(
                id=c.id,
                module_type=c.module_type,
                title=c.title,
                summary=c.summary,
                status=c.status,
                ticket_ref=c.ticket_ref,
                amount_paise=c.amount_paise,
                is_simulated=c.is_simulated,
            )
            for c in user.cases
        ],
    )


async def missing(request, exc):
    return JSONResponse({"detail": "Record not found"}, 404)


async def invalid(request, exc):
    if isinstance(exc, (insurance.InvalidClaim, insurance.Conflict)):
        return JSONResponse({"detail": str(exc)}, exc.status_code)
    return JSONResponse({"detail": "Invalid data"}, 422)


async def unavailable(request, exc):
    return JSONResponse({"detail": "Voice or AI unavailable. Enter claim fields manually.",
                         "code": exc.code, "fallback": "manual"}, 503)


async def limits(request: Request, call_next):
    prefix = get_settings().api_v1_prefix
    uploads = {"/speech/transcribe", "/ai/speech/transcribe", "/ai/fraud/screenshot", "/ai/loan/kfs/extract"}
    max_size = 5 * 1024**2 if request.url.path.removeprefix(prefix) in uploads else 65536
    if request.method in {"POST", "PATCH"}:
        size = request.headers.get("content-length", "")
        if not size and request.headers.get("transfer-encoding") is None and request.url.path in {
            prefix + "/demo/persona/reset", prefix + "/demo/reset", prefix + "/auth/demo"
        }:
            size = "0"
        if not size.isdigit() or len(size) > 12:
            return JSONResponse({"detail": "Content-Length required"}, 411)
        if int(size) > max_size:
            return JSONResponse({"detail": "Request too large"}, 413)
    from . import groq
    token=groq.start_usage()
    try:
        response=await call_next(request)
        counts=groq.usage()
    finally:
        groq.stop_usage(token)
    for name,value in counts.items():
        response.headers["X-Groq-"+name.replace("_","-")]=str(value)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Request-ID"] = uuid4().hex
    return response


app = create_app()
