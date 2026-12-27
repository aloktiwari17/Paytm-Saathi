"""Optional Groq interpreter. Returns a proposal without executing tools."""

import json
from contextvars import ContextVar

# Per-request mutable collector shared across FastAPI's task boundary.
_meter = ContextVar("groq_usage",default=None)


def start_usage():
    return _meter.set({"attempts":0,"reported":0,"prompt_tokens":0,"completion_tokens":0})


def usage():
    return dict(_meter.get() or {})


def stop_usage(token):
    _meter.reset(token)

import os

import httpx

from .sarvam import ProviderError


async def interpret(messages: list[dict], tools: list[dict]) -> dict:
    """Make a single request and accept exactly one allowlisted function call."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        raise ProviderError("provider_not_configured")
    allowed = {tool["function"]["name"] for tool in tools}
    if not allowed:
        raise ProviderError("provider_invalid_input")
    model = os.getenv("GROQ_MODEL", "").strip() or "openai/gpt-oss-20b"
    payload = {
        "model": model,
        "messages": messages,
        "tools": tools,
        "tool_choice": "required",
        "parallel_tool_calls": False,
        "temperature": 0.1,
        "max_completion_tokens": 384 if allowed=={"ask_user"} else 1600,
    }
    if model in {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}:
        payload["reasoning_effort"] = "low"
    meter=_meter.get()
    if meter is not None:
        meter["attempts"]+=1
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20, connect=5)) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json=payload,
            )
    except httpx.TimeoutException:
        raise ProviderError("provider_timeout") from None
    except (httpx.HTTPError, ValueError):
        raise ProviderError("provider_unavailable") from None

    if not response.is_success:
        code = {
            400: "provider_invalid_input",
            401: "provider_auth_failed",
            402: "provider_quota_exhausted",
            403: "provider_auth_failed",
            413: "provider_input_too_large",
            422: "provider_invalid_input",
            429: "provider_rate_limited",
        }.get(response.status_code, "provider_unavailable")
        raise ProviderError(code)

    try:
        result=response.json()
        counts=result.get("usage") or {}
        if meter is not None and all(type(counts.get(k)) is int for k in ("prompt_tokens","completion_tokens")):
            meter["reported"]+=1
            for k in ("prompt_tokens","completion_tokens"):
                meter[k]+=counts[k]
        (choice,) = result["choices"]
        if choice.get("finish_reason") == "length":
            raise ValueError
        (call,) = choice["message"]["tool_calls"]
        function = call["function"]
        name = function["name"]
        if call.get("type", "function") != "function" or name not in allowed:
            raise ValueError
        arguments = json.loads(function["arguments"])
        if not isinstance(arguments, dict):
            raise ValueError
        json.dumps(arguments, allow_nan=False)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, RecursionError):
        raise ProviderError("provider_invalid_response") from None
    return {"name": name, "arguments": arguments}
