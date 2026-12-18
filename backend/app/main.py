from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.router import build_ai_router
from app.cases.models import DemoUser
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.database.base import to_ist_iso, utc_now
from app.database.seed import DEMO_USER_ID, reset_demo_data, seed_demo_data
from app.database.session import SessionLocal, get_db, init_db
from app.services.ai.base import AIProvider, AIProviderUnavailableError, SpeechProvider
from app.services.ai.factory import create_ai_provider, create_speech_provider


class HealthResponse(BaseModel):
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
    cash_before_emi_paise: int
    is_simulated: bool
    sample_cases: list[DemoCaseFixture]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_demo_data(db)
    yield


def create_app(
    *,
    settings: Settings | None = None,
    ai_provider: AIProvider | None = None,
    speech_provider: SpeechProvider | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    ai_provider = ai_provider or create_ai_provider(settings)
    speech_provider = speech_provider or create_speech_provider(settings)

    app.include_router(
        build_ai_router(ai_provider, speech_provider, settings),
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
        f"{settings.api_v1_prefix}/demo/reset",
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
        cash_before_emi_paise=user.cash_before_emi_paise,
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


app = create_app()
