from __future__ import annotations

from fastapi import APIRouter, FastAPI

from app.ai.config_loader import load_selected_config
from app.ai.routes._helpers import AIRouteContext
from app.ai.routes.fraud import register_fraud_routes
from app.ai.routes.insurance import register_insurance_routes
from app.ai.routes.intent import register_intent_routes
from app.ai.routes.loan import register_loan_routes
from app.ai.routes.speech import register_speech_routes
from app.ai.routes.twin import register_twin_routes
from app.ai.schemas.common import SelectedConfig
from app.core.config import Settings
from app.services.ai.base import AIProvider, SpeechProvider


def build_ai_router(
    ai_provider: AIProvider,
    speech_provider: SpeechProvider,
    settings: Settings,
    app: FastAPI | None = None,
) -> APIRouter:
    """Assemble all 6 modular AI domain sub-routers under `/api/v1/ai`."""
    router = APIRouter(prefix="/ai", tags=["ai"])
    selected_cfg: SelectedConfig = load_selected_config(settings.ai_selected_config_path or None)
    allow_override = settings.environment.strip().lower() == "development"
    ctx = AIRouteContext(
        ai_provider=ai_provider,
        speech_provider=speech_provider,
        settings=settings,
        selected_cfg=selected_cfg,
        allow_override=allow_override,
    )
    if app is not None:
        app.state.fraud_context = ctx
        app.state.speech_provider = speech_provider
        app.state.speech_limit = settings.speech_daily_request_limit
    register_intent_routes(router, ctx)
    register_speech_routes(router, ctx)
    register_loan_routes(router, ctx)
    register_insurance_routes(router, ctx)
    register_fraud_routes(router, ctx)
    register_twin_routes(router, ctx)
    return router
