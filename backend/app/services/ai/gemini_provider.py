from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import time
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.ai.safety.redact import redact_sensitive_text
from app.services.ai.base import (
    AIProvider,
    AIProviderUnavailableError,
    LLMUsage,
    MediaInput,
    ParsedResult,
    ProviderMetadata,
    TextResult,
)
from app.services.ai.resilience import CircuitBreaker, EvalDiskCache, run_with_resilience

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_USER_AGENT = (
    "Mozilla/5.0 (compatible; Google-Agent; "
    "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
)


def _extract_json_block(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


class GeminiProvider(AIProvider):
    """Async httpx client for the Gemini REST generateContent API."""

    supports_vision: bool = True
    supports_audio: bool = True

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.1-flash-lite",
        *,
        timeout_s: float = 30.0,
        max_retries: int = 2,
        max_concurrency: int = 8,
        circuit_breaker_threshold: int = 5,
        circuit_breaker_reset_s: float = 60.0,
        eval_cache_dir: str = "",
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout_s = timeout_s
        self._max_retries = max_retries
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._breaker = CircuitBreaker(circuit_breaker_threshold, circuit_breaker_reset_s)
        self._cache = EvalDiskCache(eval_cache_dir or None)
        self._base_url = "https://generativelanguage.googleapis.com/v1beta"

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="gemini",
            is_mock=False,
            model_name=self._model,
            supports_vision=True,
            supports_audio=True,
        )

    async def health_check(self) -> bool:
        if not self._api_key or self._breaker.is_open:
            return False
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(
                    f"{self._base_url}/models/{self._model}",
                    params={"key": self._api_key},
                    headers={"User-Agent": _USER_AGENT},
                )
                return r.status_code == 200
        except Exception:
            return False

    async def _call_api(
        self,
        system: str,
        user: str,
        *,
        images: list[MediaInput] | None = None,
        audio: MediaInput | None = None,
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> tuple[str, int, int, float]:
        if not self._api_key:
            raise AIProviderUnavailableError(
                "GEMINI_API_KEY is not configured.",
                provider="gemini",
                retryable=False,
            )

        parts: list[dict[str, Any]] = [{"text": user}]
        if images:
            for img in images:
                parts.append(
                    {
                        "inlineData": {
                            "mimeType": img.mime_type,
                            "data": base64.b64encode(img.data).decode("ascii"),
                        }
                    }
                )
        if audio:
            parts.append(
                {
                    "inlineData": {
                        "mimeType": audio.mime_type,
                        "data": base64.b64encode(audio.data).decode("ascii"),
                    }
                }
            )

        gen_cfg: dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max(max_tokens, 2048) if json_mode else max_tokens,
        }
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": gen_cfg,
        }

        url = f"{self._base_url}/models/{self._model}:generateContent"
        req_timeout = timeout or self._timeout_s

        async def _do_post() -> tuple[str, int, int, float]:
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=req_timeout) as client:
                    resp = await client.post(
                        url,
                        params={"key": self._api_key},
                        headers={
                            "Content-Type": "application/json",
                            "User-Agent": _USER_AGENT,
                        },
                        json=payload,
                    )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                raise AIProviderUnavailableError(
                    f"Gemini network/timeout error: {type(exc).__name__}",
                    provider="gemini",
                    retryable=True,
                ) from exc

            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise AIProviderUnavailableError(
                    f"Gemini transient HTTP {resp.status_code}",
                    provider="gemini",
                    retryable=True,
                )
            if resp.status_code >= 400:
                raise AIProviderUnavailableError(
                    f"Gemini HTTP {resp.status_code}: {resp.text[:200]}",
                    provider="gemini",
                    retryable=False,
                )

            body = resp.json()
            candidates = body.get("candidates") or []
            if not candidates:
                raise AIProviderUnavailableError(
                    "Gemini returned no candidates.",
                    provider="gemini",
                    retryable=True,
                )
            cand_parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(
                p.get("text", "")
                for p in cand_parts
                if isinstance(p, dict) and not p.get("thought")
            )
            usage_meta = body.get("usageMetadata") or {}
            in_tok = int(usage_meta.get("promptTokenCount", 0))
            out_tok = int(usage_meta.get("candidatesTokenCount", 0))
            return text, in_tok, out_tok, latency_ms

        return await run_with_resilience(
            _do_post,
            provider_name="gemini",
            breaker=self._breaker,
            semaphore=self._semaphore,
            max_retries=self._max_retries,
        )

    async def generate_structured(
        self,
        system: str,
        user: str,
        schema: type[T],
        *,
        images: list[MediaInput] | None = None,
        audio: MediaInput | None = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> ParsedResult[T]:
        redacted_user = redact_sensitive_text(user)
        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        full_system = (
            f"{system}\n\nRespond ONLY with a single valid JSON object matching this JSON Schema:\n"
            f"{schema_json}"
        )

        media_hashes = [
            hashlib.sha256(m.data).hexdigest()[:16]
            for m in ([*(images or []), *([audio] if audio else [])])
        ]
        cache_key = self._cache.make_key(
            {
                "provider": "gemini",
                "model": self._model,
                "system": full_system,
                "user": redacted_user.text,
                "schema": schema.__name__,
                "media": media_hashes,
                "temperature": temperature,
            }
        )
        if self._cache.enabled:
            hit = self._cache.get(cache_key)
            if hit is not None:
                try:
                    parsed = schema.model_validate(hit["data"])
                    return ParsedResult(
                        data=parsed,
                        raw_text=hit.get("raw_text", ""),
                        usage=LLMUsage(
                            input_tokens=hit.get("input_tokens", 0),
                            output_tokens=hit.get("output_tokens", 0),
                            latency_ms=0.1,
                            cached=True,
                            redactions=redacted_user.categories,
                        ),
                        provider="gemini",
                        model=self._model,
                        is_mock=False,
                    )
                except ValidationError:
                    pass

        raw_text, in_tok, out_tok, latency_ms = await self._call_api(
            full_system,
            redacted_user.text,
            images=images,
            audio=audio,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )

        repaired = False
        try:
            parsed = schema.model_validate_json(_extract_json_block(raw_text))
        except ValidationError as first_err:
            # One automatic repair retry
            repaired = True
            repair_prompt = (
                f"Your previous JSON failed Pydantic validation:\n{first_err}\n\n"
                f"Previous output:\n{raw_text[:1500]}\n\n"
                "Return ONLY the corrected valid JSON object matching the schema."
            )
            raw2, in2, out2, lat2 = await self._call_api(
                full_system,
                repair_prompt,
                json_mode=True,
                temperature=0.0,
                max_tokens=max_tokens,
                timeout=timeout,
            )
            in_tok += in2
            out_tok += out2
            latency_ms = round(latency_ms + lat2, 2)
            raw_text = raw2
            try:
                parsed = schema.model_validate_json(_extract_json_block(raw_text))
            except ValidationError as second_err:
                raise AIProviderUnavailableError(
                    f"Gemini returned invalid structured JSON after repair: {second_err.error_count()} errors",
                    provider="gemini",
                    retryable=True,
                ) from second_err

        if self._cache.enabled:
            self._cache.set(
                cache_key,
                {
                    "data": parsed.model_dump(mode="json"),
                    "raw_text": raw_text,
                    "input_tokens": in_tok,
                    "output_tokens": out_tok,
                },
            )

        return ParsedResult(
            data=parsed,
            raw_text=raw_text,
            usage=LLMUsage(
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=latency_ms,
                cached=False,
                repaired=repaired,
                redactions=redacted_user.categories,
            ),
            provider="gemini",
            model=self._model,
            is_mock=False,
        )

    async def generate_text(
        self,
        system: str,
        user: str,
        *,
        images: list[MediaInput] | None = None,
        audio: MediaInput | None = None,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> TextResult:
        redacted_user = redact_sensitive_text(user)
        cache_key = self._cache.make_key(
            {
                "provider": "gemini_text",
                "model": self._model,
                "system": system,
                "user": redacted_user.text,
                "temperature": temperature,
            }
        )
        if self._cache.enabled:
            hit = self._cache.get(cache_key)
            if hit is not None:
                return TextResult(
                    text=hit["text"],
                    usage=LLMUsage(
                        input_tokens=hit.get("input_tokens", 0),
                        output_tokens=hit.get("output_tokens", 0),
                        latency_ms=0.1,
                        cached=True,
                        redactions=redacted_user.categories,
                    ),
                    provider="gemini",
                    model=self._model,
                    is_mock=False,
                )

        text, in_tok, out_tok, latency_ms = await self._call_api(
            system,
            redacted_user.text,
            images=images,
            audio=audio,
            json_mode=False,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        if self._cache.enabled:
            self._cache.set(
                cache_key,
                {"text": text, "input_tokens": in_tok, "output_tokens": out_tok},
            )
        return TextResult(
            text=text.strip(),
            usage=LLMUsage(
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=latency_ms,
                cached=False,
                redactions=redacted_user.categories,
            ),
            provider="gemini",
            model=self._model,
            is_mock=False,
        )
