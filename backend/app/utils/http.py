"""
Shared async HTTP helper with automatic retry/backoff for transient failures.

Every external provider client (news + stock) routes its calls through
`get_json` so retry/timeout/error-handling behavior is consistent and
defined in exactly one place.
"""
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.logging import get_logger

logger = get_logger(__name__)

DEFAULT_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


class ProviderRequestError(Exception):
    """Raised when an upstream provider call fails after retries."""

    def __init__(self, provider: str, message: str, status_code: int | None = None):
        self.provider = provider
        self.status_code = status_code
        super().__init__(f"[{provider}] {message}")


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
    retry=retry_if_exception_type((httpx.TransportError, httpx.HTTPStatusError)),
)
async def _request(
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
) -> httpx.Response:
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        response = await client.request(method, url, params=params, headers=headers, json=json_body)
        if response.status_code == 429:
            logger.warning("Rate limited by %s", url)
        response.raise_for_status()
        return response


async def get_json(
    provider: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    """GET `url` and return parsed JSON, wrapping any failure in `ProviderRequestError`."""
    try:
        response = await _request("GET", url, params=params, headers=headers)
        return response.json()
    except httpx.HTTPStatusError as exc:
        logger.error("%s HTTP error %s: %s", provider, exc.response.status_code, exc.response.text[:200])
        raise ProviderRequestError(provider, str(exc), status_code=exc.response.status_code) from exc
    except httpx.TransportError as exc:
        logger.error("%s transport error: %s", provider, exc)
        raise ProviderRequestError(provider, str(exc)) from exc
