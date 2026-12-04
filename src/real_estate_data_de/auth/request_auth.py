"""Authentication contracts and implementations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, final


class RequestAuth(Protocol):
    """Supplies authentication headers and query parameters for HTTP requests."""

    def headers(self) -> Mapping[str, str]: ...

    def params(self) -> Mapping[str, str]: ...


@final
class OpenAuth:
    """No-op authentication for public Open Data APIs."""

    def headers(self) -> Mapping[str, str]:
        """Return empty headers."""
        return {}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}


@final
class ApiKeyAuth:
    """Header-based API key authentication for commercial APIs."""

    def __init__(self, header_name: str, api_key: str) -> None:
        self._header_name = header_name
        self._api_key = api_key

    def headers(self) -> Mapping[str, str]:
        """Return header carrying the API key."""
        return {self._header_name: self._api_key}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}
