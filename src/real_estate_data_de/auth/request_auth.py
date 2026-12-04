"""Authentication contracts and implementations."""

from __future__ import annotations

import base64
from collections.abc import Mapping
from typing import Protocol, final


class RequestAuth(Protocol):
    """Supplies authentication headers, query parameters, and readiness for HTTP requests."""

    def headers(self) -> Mapping[str, str]: ...

    def params(self) -> Mapping[str, str]: ...

    def ready(self) -> bool: ...


@final
class OpenAuth:
    """No-op authentication for public Open Data APIs."""

    def headers(self) -> Mapping[str, str]:
        """Return empty headers."""
        return {}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}

    def ready(self) -> bool:
        """Open APIs require no credentials and are always ready."""
        return True


@final
class ApiKeyAuth:
    """Header-based API key authentication for commercial APIs."""

    def __init__(self, header_name: str, api_key: str) -> None:
        self._header_name = header_name
        self._api_key = api_key

    def headers(self) -> Mapping[str, str]:
        """Return header carrying the API key or fail fast when unconfigured."""
        if not self.ready():
            raise ValueError("ApiKeyAuth requires non-empty header_name and api_key")
        return {self._header_name.strip(): self._api_key.strip()}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}

    def ready(self) -> bool:
        """Indicate whether both header name and API key are non-empty."""
        return bool(self._header_name.strip() and self._api_key.strip())


@final
class QueryKeyAuth:
    """Query-parameter-based API key authentication for commercial APIs."""

    def __init__(self, param_name: str, api_key: str) -> None:
        self._param_name = param_name
        self._api_key = api_key

    def headers(self) -> Mapping[str, str]:
        """Return empty headers."""
        return {}

    def params(self) -> Mapping[str, str]:
        """Return query parameter carrying the API key or fail fast when unconfigured."""
        if not self.ready():
            raise ValueError("QueryKeyAuth requires non-empty param_name and api_key")
        return {self._param_name.strip(): self._api_key.strip()}

    def ready(self) -> bool:
        """Indicate whether both parameter name and API key are non-empty."""
        return bool(self._param_name.strip() and self._api_key.strip())


@final
class BasicAuth:
    """HTTP Basic authentication encoding username and password."""

    def __init__(self, username: str, password: str) -> None:
        self._username = username
        self._password = password

    def headers(self) -> Mapping[str, str]:
        """Return Authorization Basic header or fail fast when unconfigured."""
        if not self.ready():
            raise ValueError("BasicAuth requires non-empty username and password")
        raw = f"{self._username.strip()}:{self._password}".encode()
        encoded = base64.b64encode(raw).decode("ascii")
        return {"Authorization": f"Basic {encoded}"}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}

    def ready(self) -> bool:
        """Indicate whether both username and password are non-empty."""
        return bool(self._username.strip() and self._password.strip())


@final
class BearerAuth:
    """Static Bearer token authentication."""

    def __init__(self, token: str) -> None:
        self._token = token

    def headers(self) -> Mapping[str, str]:
        """Return Authorization Bearer header or fail fast when unconfigured."""
        if not self.ready():
            raise ValueError("BearerAuth requires a non-empty token")
        return {"Authorization": f"Bearer {self._token.strip()}"}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}

    def ready(self) -> bool:
        """Indicate whether the bearer token is non-empty."""
        return bool(self._token.strip())
