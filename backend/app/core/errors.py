from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.services.ai.base import AIProviderUnavailableError
from app.ai.ocr import OCRUnavailable, UnreadableImage


def register_exception_handlers(app: FastAPI) -> None:
    """Register unified JSON error handlers without leaking stack traces."""

    @app.exception_handler(OCRUnavailable)
    async def ocr_unavailable(request, exc):
        return JSONResponse({"detail": "OCR unavailable. Enter text manually.", "fallback": "manual"}, 503)

    @app.exception_handler(UnreadableImage)
    async def unreadable_image(request, exc):
        return JSONResponse({"detail": "Cannot read image. Upload a clearer copy or enter text.", "fallback": "manual"}, 422)

    @app.exception_handler(AIProviderUnavailableError)
    async def ai_provider_unavailable_handler(
        request: Request, exc: AIProviderUnavailableError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={
                "error": {
                    "code": "AI_PROVIDER_UNAVAILABLE",
                    "message": exc.message,
                    "details": exc.details or None,
                    "retryable": exc.retryable,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [{"loc": e["loc"], "type": e["type"]} for e in exc.errors()]
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Invalid request",
                "errors": errors,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Invalid request payload.",
                    "details": jsonable_encoder(errors),
                    "retryable": False,
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected server error occurred.",
                    "retryable": True,
                }
            },
        )
