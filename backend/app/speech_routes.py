"""Authenticated push-to-talk and playback. Speech never mutates a claim."""

import io
import re
import struct
import wave
from typing import Annotated, Literal

from fastapi import Request, APIRouter, Form, Header, HTTPException, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field

from . import sarvam, auth, store
from datetime import datetime
from .insurance import IST
from .auth import Owner, guard

router = APIRouter(tags=["Speech"])
MAX_AUDIO_BYTES = 4 * 1024 * 1024
Language = Literal["hi-IN", "mr-IN", "en-IN", "unknown", "hinglish"]
HINT = {"hi-IN":"hi", "en-IN":"en", "mr-IN":"mr", "unknown":"auto", "hinglish":"hinglish"}
NO_STORE = {"Cache-Control": "no-store"}


def budget(request, reserve=False):
    day = datetime.now(IST).date().isoformat()
    limit = max(0, request.app.state.speech_limit)
    with store._transaction(write=reserve) as conn:
        used = conn.exec_driver_sql("SELECT requests FROM speech_usage WHERE day=?", (day,)).scalar() or 0
        if reserve:
            if used >= limit:
                raise HTTPException(429, "Daily speech limit reached")
            conn.exec_driver_sql("INSERT INTO speech_usage(day,requests) VALUES (?,1) "
                                 "ON CONFLICT(day) DO UPDATE SET requests=requests+1", (day,))
        return max(0, limit-used-int(reserve))


async def authorize_speech(request: Request, allowed: bool):
    provider = getattr(request.app.state, "speech_provider", None)
    if provider is None:
        raise HTTPException(503, "Speech provider is not configured")
    if provider.metadata().is_mock:
        return provider
    auth.current(await auth.bearer(request))
    if not allowed:
        raise HTTPException(403, "Speech requires X-Allow-Paid: true")
    budget(request, True)
    return provider


@router.get("/speech/config")
def config(owner: Owner, request: Request, response: Response):
    response.headers.update(NO_STORE)
    meta = request.app.state.speech_provider.metadata()
    return dict(mock=meta.is_mock, provider=meta.provider_name, model=meta.model_name,
                remaining=budget(request), max_seconds=30)


def guard_speech(text: str) -> None:
    # Permit reports of credential requests and safety reminders. Never strip
    # digits to make a potential credential pass the regular guard.
    checked = re.sub(
        r"(?i)(?:asked (?:me )?for (?:my |an )?|never share (?:your )?)"
        r"(?:otp|pin)(?=\s*[.!?।]?\s*$)|"
        r"(?:ओटीपी|पिन)\s+(?:मांगा|मागितला|मत बताएं|सांगू नका)(?=\s*[.!?।]?\s*$)",
        "", text,
    )
    guard(checked)


class Transcript(BaseModel):
    confidence: float | None = None
    uncertain: bool = True
    transcript: str
    language_code: str
    requires_review: Literal[True] = True


@router.post("/speech/transcribe")
async def transcribe(
    request: Request, owner: Owner,
    file: UploadFile,
    response: Response,
    language: Annotated[Language, Form()] = "unknown",
    x_allow_paid: bool = Header(False),
) -> Transcript:
    """Transcribe a synthetic voice clip of up to 30 seconds for editing."""
    response.headers.update(NO_STORE)
    try:
        audio = await file.read(MAX_AUDIO_BYTES + 1)
    finally:
        await file.close()
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "audio_too_large")
    if not audio:
        raise HTTPException(422, "audio_empty")
    mime = (file.content_type or "").partition(";")[0].strip().lower()
    if mime not in sarvam.AUDIO_FORMATS:
        raise HTTPException(415, "unsupported_audio_format")
    # For compressed formats, Saaras enforces the REST duration limit.
    if sarvam.AUDIO_FORMATS[mime] == "wav":
        try:
            with wave.open(io.BytesIO(audio), "rb") as source:
                if source.getnframes() > 30 * source.getframerate():
                    raise HTTPException(422, "audio_exceeds_30_seconds")
                if not source.getnframes() or not source.getframerate():
                    raise HTTPException(422, "invalid_wav")
        except (wave.Error, EOFError, struct.error, ValueError):
            raise HTTPException(422, "invalid_wav") from None
    provider = await authorize_speech(request, x_allow_paid)
    out = await provider.transcribe(audio, mime, HINT[language])
    if not out.text.strip():
        raise HTTPException(422, "speech_unclear")
    guard_speech(out.text)
    codes = {"en":"en-IN", "mr":"mr-IN", "hi":"hi-IN", "hinglish":"hi-IN"}
    score = out.confidence if 0 < out.confidence <= 1 else None
    return Transcript(transcript=out.text,language_code=codes.get(out.language,language),
                      confidence=score,uncertain=score is None or score<0.85)


class SpeechRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=2500)
    language: Language = "hi-IN"


@router.post(
    "/speech/synthesize",
    response_class=Response,
    responses={200: {"content": {"audio/wav": {"schema": {"type": "string", "format": "binary"}}}}},
)
async def synthesize(request: Request, owner: Owner, body: SpeechRequest, x_allow_paid: bool = Header(False)) -> Response:
    """Play back demo text. Only send reviewed copy and synthetic data."""
    guard_speech(body.text)
    provider = await authorize_speech(request, x_allow_paid)
    data = await provider.synthesize(body.text, HINT[body.language])
    return Response(data.audio_bytes, media_type=data.mime_type, headers=NO_STORE)
