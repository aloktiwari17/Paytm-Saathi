from __future__ import annotations

from app.speech_routes import authorize_speech, MAX_AUDIO_BYTES
from fastapi import Request, HTTPException, APIRouter, File, Form, Header, UploadFile
from fastapi.responses import JSONResponse

from app.ai.routes._helpers import AIRouteContext
from app.ai.schemas.intent_speech import (
    SpeechSynthesizeRequest,
    SpeechSynthesizeResponse,
    SpeechTranscribeResponse,
)
from app.ai.speech.service import synthesize_speech, transcribe_audio
from app.services.ai.base import AIProviderUnavailableError


def register_speech_routes(router: APIRouter, ctx: AIRouteContext) -> None:
    @router.post("/speech/transcribe", response_model=SpeechTranscribeResponse)
    async def speech_transcribe(
        request: Request, x_allow_paid: bool = Header(False),
        audio: UploadFile = File(...),
        language_hint: str = Form("auto"),
        x_saathi_approach: str | None = Header(default=None),
    ) -> SpeechTranscribeResponse:
        audio_bytes = await audio.read(MAX_AUDIO_BYTES+1)
        if not audio_bytes or len(audio_bytes)>MAX_AUDIO_BYTES:
            raise HTTPException(422, "Invalid audio size")
        provider = await authorize_speech(request, x_allow_paid)
        mime = audio.content_type or "audio/wav"
        apply_post = x_saathi_approach != "S2"
        try:
            out = await transcribe_audio(
                audio_bytes,
                mime,
                language_hint,
                provider,
                apply_postprocessing=apply_post,
            )
        except AIProviderUnavailableError as exc:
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
        return SpeechTranscribeResponse(
            transcript=out.transcript,
            raw_transcript=out.raw_transcript,
            detected_language=out.detected_language,
            confidence=out.confidence,
            normalized_amounts_paise=out.normalized_amounts_paise,
            provider=out.provider,
            meta=ctx.meta(
                approach="S1" if apply_post else "S2",
                language=out.detected_language,
                latency_ms=out.latency_ms,
                redactions=out.redactions,
                use_speech=True,
            ),
        )

    @router.post("/speech/synthesize", response_model=SpeechSynthesizeResponse)
    async def speech_synthesize(req: SpeechSynthesizeRequest, request: Request, x_allow_paid: bool = Header(False)) -> SpeechSynthesizeResponse:
        provider = await authorize_speech(request, x_allow_paid)
        try:
            b64, audio_obj, red_cats = await synthesize_speech(
                req.text, req.language, provider
            )
        except AIProviderUnavailableError as exc:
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
        return SpeechSynthesizeResponse(
            audio_base64=b64,
            mime_type=audio_obj.mime_type,
            language=audio_obj.language,
            meta=ctx.meta(
                approach="tts",
                language=audio_obj.language,
                latency_ms=audio_obj.latency_ms,
                redactions=red_cats,
                use_speech=True,
            ),
        )

    # ------------------------------------------------------------------
    # 4. Loan: KFS Extract, Explain, What-If, Teach-Back
    # ------------------------------------------------------------------
