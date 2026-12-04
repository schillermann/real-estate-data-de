"""HTTP endpoint contract, live httpx implementation, and offline fake."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, final

import httpx

from real_estate_data_de.auth.request_auth import RequestAuth
from real_estate_data_de.http.wire_payload import WirePayload


class HttpEndpoint(Protocol):
    """Performs HTTP GET requests against an external API."""

    def fetch(self, url: str, params: Mapping[str, str]) -> WirePayload: ...


@final
class LiveEndpoint:
    """Thin httpx encapsulation with timeout and injected RequestAuth."""

    def __init__(self, auth: RequestAuth, timeout: float, user_agent: str) -> None:
        self._auth = auth
        self._timeout = timeout
        self._user_agent = user_agent

    def fetch(self, url: str, params: Mapping[str, str]) -> WirePayload:
        """Execute an HTTP GET request and fail fast on transport or non-2xx errors."""
        merged_headers = {"User-Agent": self._user_agent, **self._auth.headers()}
        merged_params = {**self._auth.params(), **params}
        try:
            response = httpx.get(
                url,
                params=merged_params,
                headers=merged_headers,
                timeout=self._timeout,
                follow_redirects=True,
            )
        except httpx.HTTPError as exc:
            raise RuntimeError(f"HTTP request failed for {url}: {exc}") from exc
        payload = WirePayload(response.status_code, response.content)
        if not payload.ok():
            raise RuntimeError(f"HTTP {response.status_code} from {url}")
        return payload


@final
class FakeEndpoint:
    """Deterministic in-memory HTTP endpoint for offline unit tests."""

    def __init__(self, responses: Mapping[str, WirePayload]) -> None:
        self._responses = responses

    def fetch(self, url: str, params: Mapping[str, str]) -> WirePayload:
        """Return matching WirePayload by exact URL or substring key."""
        if url in self._responses:
            payload = self._responses[url]
        else:
            matches = [v for k, v in self._responses.items() if k in url]
            if not matches:
                raise RuntimeError(f"No fake HTTP response registered for {url}")
            payload = matches[0]
        if not payload.ok():
            raise RuntimeError(f"Fake HTTP error from {url}")
        return payload
