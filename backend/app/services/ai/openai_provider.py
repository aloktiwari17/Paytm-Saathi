from __future__ import annotations

import asyncio
import base64
import hashlib
import json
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
from app.services.ai.gemini_provider import _extract_json_block
from app.services.ai.resilience import CircuitBreaker, EvalDiskCache, run_with_resilience

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(AIProvider):
    """Async httpx client for OpenAI Chat Completions API."""

    supports_vision: bool = True
    supports_audio: bool = False

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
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
        self._base_url = "https://api.openai.com/v1"

    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            provider_name="openai",
            is_mock=False,
            model_name=self._model,
            supports_vision=True,
            supports_audio=False,
        )

    async def health_check(self) -> bool:
        return bool(self._api_key) and not self._breaker.is_open

    async def _call_api(
        self,
        system: str,
        user: str,
        *,
        images: list[MediaInput] | None = None,
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout: float | None = None,
    ) -> tuple[str, int, int, float]:
        if not self._api_key:
            raise AIProviderUnavailableError(
                "OPENAI_API_KEY is not configured.",
                provider="openai",
                retryable=False,
            )

        user_content: Any
        if images:
            content_parts: list[dict[str, Any]] = [{"type": "text", "text": user}]
            for img in images:
                b64 = base64.b64encode(img.data).decode("ascii")
                content_parts.append(
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{img.mime_type};base64,{b64}"},
                    }
                )
            user_content = content_parts
        else:
            user_content = user

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        req_timeout = timeout or self._timeout_s

        async def _do_post() -> tuple[str, int, int, float]:
            t0 = time.perf_counter()
            try:
                async with httpx.AsyncClient(timeout=req_timeout) as client:
                    resp = await client.post(
                        f"{self._base_url}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {self._api_key}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                raise AIProviderUnavailableError(
                    f"OpenAI network/timeout error: {type(exc).__name__}",
                    provider="openai",
                    retryable=True,
                ) from exc

            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            if resp.status_code in (429, 500, 502, 503, 504):
                raise AIProviderUnavailableError(
                    f"OpenAI transient HTTP {resp.status_code}",
                    provider="openai",
                    retryable=True,
                )
            if resp.status_code >= 400:
                raise AIProviderUnavailableError(
                    f"OpenAI HTTP {resp.status_code}: {resp.text[:200]}",
                    provider="openai",
                    retryable=False,
                )

            body = resp.json()
            text = body["choices"][0]["message"]["content"] or ""
            usage = body.get("usage") or {}
            return (
                text,
                int(usage.get("prompt_tokens", 0)),
                int(usage.get("completion_tokens", 0)),
                latency_ms,
            )

        return await run_with_resilience(
            _do_post,
            provider_name="openai",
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
            f"{system}\n\nRespond ONLY with a valid JSON object matching this JSON Schema:\n"
            f"{schema_json}"
        )
        media_hashes = [hashlib.sha256(m.data).hexdigest()[:16] for m in (images or [])]
        cache_key = self._cache.make_key(
            {
                "provider": "openai",
                "model": self._model,
                "system": full_system,
                "user": redacted_user.text,
                "schema": schema.__name__,
                "media": media_hashes,
            }
        )
        if self._cache.enabled:
            hit = self._cache.get(cache_key)
            if hit is not None:
                try:
                    return ParsedResult(
                        data=schema.model_validate(hit["data"]),
                        raw_text=hit.get("raw_text", ""),
                        usage=LLMUsage(
                            input_tokens=hit.get("input_tokens", 0),
                            output_tokens=hit.get("output_tokens", 0),
                            latency_ms=0.1,
                            cached=True,
                            redactions=redacted_user.categories,
                        ),
                        provider="openai",
                        model=self._model,
                        is_mock=False,
                    )
                except ValidationError:
                    pass

        raw_text, in_tok, out_tok, latency_ms = await self._call_api(
            full_system,
            redacted_user.text,
            images=images,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        repaired = False
        try:
            parsed = schema.model_validate_json(_extract_json_block(raw_text))
        except ValidationError as first_err:
            repaired = True
            repair_prompt = (
                f"Fix the JSON validation error:\n{first_err}\nPrevious:\n{raw_text[:1500]}"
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
                    "OpenAI returned invalid structured JSON after repair.",
                    provider="openai",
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
                repaired=repaired,
                redactions=redacted_user.categories,
            ),
            provider="openai",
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
        text, in_tok, out_tok, latency_ms = await self._call_api(
            system,
            redacted_user.text,
            images=images,
            json_mode=False,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        return TextResult(
            text=text.strip(),
            usage=LLMUsage(
                input_tokens=in_tok,
                output_tokens=out_tok,
                latency_ms=latency_ms,
                redactions=redacted_user.categories,
            ),
            provider="openai",
            model=self._model,
            is_mock=False,
        )
