from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, TypeVar

from app.services.ai.base import AIProviderUnavailableError

logger = logging.getLogger(__name__)
R = TypeVar("R")


class CircuitBreaker:
    """Simple consecutive-failure circuit breaker for external AI/Speech providers."""

    def __init__(self, threshold: int = 5, reset_seconds: float = 60.0) -> None:
        self.threshold = max(1, threshold)
        self.reset_seconds = max(1.0, reset_seconds)
        self._failure_count = 0
        self._opened_at: float | None = None

    @property
    def is_open(self) -> bool:
        if self._opened_at is None:
            return False
        if (time.monotonic() - self._opened_at) >= self.reset_seconds:
            # Half-open: allow next probe
            self._opened_at = None
            self._failure_count = 0
            return False
        return True

    @property
    def failure_count(self) -> int:
        return self._failure_count

    def record_success(self) -> None:
        self._failure_count = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failure_count += 1
        if self._failure_count >= self.threshold:
            self._opened_at = time.monotonic()

    def reset(self) -> None:
        self._failure_count = 0
        self._opened_at = None


class EvalDiskCache:
    """Evaluation-only on-disk JSON cache keyed by SHA-256 of request inputs."""

    def __init__(self, cache_dir: str | Path | None) -> None:
        self._dir = Path(cache_dir) if cache_dir else None
        if self._dir is not None:
            self._dir.mkdir(parents=True, exist_ok=True)

    @property
    def enabled(self) -> bool:
        return self._dir is not None

    @staticmethod
    def make_key(parts: dict[str, Any]) -> str:
        raw = json.dumps(parts, sort_keys=True, ensure_ascii=True, default=str).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        if self._dir is None:
            return None
        path = self._dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def set(self, key: str, value: dict[str, Any]) -> None:
        if self._dir is None:
            return
        path = self._dir / f"{key}.json"
        try:
            path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
        except Exception:
            logger.debug("EvalDiskCache write failed for key %s", key)


async def run_with_resilience(
    func: Callable[[], Awaitable[R]],
    *,
    provider_name: str,
    breaker: CircuitBreaker,
    semaphore: asyncio.Semaphore,
    max_retries: int = 2,
    base_delay_s: float = 0.5,
) -> R:
    """Execute an async provider call with circuit breaker, concurrency limit, and jittered retries."""
    if breaker.is_open:
        raise AIProviderUnavailableError(
            f"{provider_name} circuit breaker is open due to repeated failures.",
            provider=provider_name,
            retryable=True,
        )

    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            async with semaphore:
                result = await func()
            breaker.record_success()
            return result
        except AIProviderUnavailableError as exc:
            last_exc = exc
            breaker.record_failure()
            if not exc.retryable or attempt >= max_retries or breaker.is_open:
                raise
        except Exception as exc:
            last_exc = exc
            breaker.record_failure()
            if attempt >= max_retries or breaker.is_open:
                raise AIProviderUnavailableError(
                    f"{provider_name} request failed: {type(exc).__name__}",
                    provider=provider_name,
                    retryable=True,
                ) from exc

        if isinstance(last_exc, AIProviderUnavailableError) and "429" in str(last_exc):
            delay = min(20.0, 4.0 * (attempt + 1)) + random.uniform(0.2, 0.8)
        else:
            delay = base_delay_s * (2**attempt) + random.uniform(0.05, 0.25)
        await asyncio.sleep(delay)

    raise AIProviderUnavailableError(
        f"{provider_name} failed after retries.",
        provider=provider_name,
        retryable=True,
    ) from last_exc
