from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

from app.services.ai.base import AIProviderUnavailableError

logger = logging.getLogger(__name__)
OutT = TypeVar("OutT")


@dataclass
class ApproachExecutionResult(Generic[OutT]):
    output: OutT
    approach_used: str
    degraded: bool
    latency_ms: float


async def execute_with_fallback(
    primary_name: str,
    fallback_name: str,
    approaches: dict[str, Callable[[], Awaitable[OutT]]],
) -> ApproachExecutionResult[OutT]:
    """Run primary approach; on live AIProviderUnavailableError, fall back to deterministic approach with degraded=True."""
    t0 = time.perf_counter()
    primary_fn = approaches.get(primary_name) or approaches[fallback_name]
    try:
        out = await primary_fn()
        return ApproachExecutionResult(
            output=out,
            approach_used=primary_name if primary_name in approaches else fallback_name,
            degraded=False,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
    except AIProviderUnavailableError as exc:
        if fallback_name == primary_name or fallback_name not in approaches:
            raise
        logger.warning(
            "Approach %s failed (%s); degrading to deterministic fallback %s",
            primary_name,
            exc.message,
            fallback_name,
        )
        out = await approaches[fallback_name]()
        return ApproachExecutionResult(
            output=out,
            approach_used=fallback_name,
            degraded=True,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
