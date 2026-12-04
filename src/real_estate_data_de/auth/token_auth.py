"""Token-backed and composable authentication decorators."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, final

from real_estate_data_de.auth.request_auth import RequestAuth


class AccessToken(Protocol):
    """Supplies a bearer token string, e.g. static or refreshed via OAuth2."""

    def value(self) -> str: ...


@final
class StaticToken:
    """Immutable AccessToken backed by a plain string."""

    def __init__(self, token: str) -> None:
        self._token = token

    def value(self) -> str:
        """Return normalized token string."""
        return self._token.strip()


@final
class TokenAuth:
    """RequestAuth decorator obtaining Bearer tokens dynamically from an AccessToken."""

    def __init__(self, token: AccessToken) -> None:
        self._token = token

    def headers(self) -> Mapping[str, str]:
        """Return Authorization Bearer header from the AccessToken or fail fast."""
        resolved = self._token.value().strip()
        if not resolved:
            raise ValueError("TokenAuth requires a non-empty AccessToken value")
        return {"Authorization": f"Bearer {resolved}"}

    def params(self) -> Mapping[str, str]:
        """Return empty query parameters."""
        return {}

    def ready(self) -> bool:
        """Indicate whether the AccessToken currently supplies a non-empty value."""
        return bool(self._token.value().strip())


@final
class CombinedAuth:
    """Decorator combining headers and query parameters of two RequestAuth objects."""

    def __init__(self, first: RequestAuth, second: RequestAuth) -> None:
        self._first = first
        self._second = second

    def headers(self) -> Mapping[str, str]:
        """Merge headers from first and second authentication objects."""
        return {**self._first.headers(), **self._second.headers()}

    def params(self) -> Mapping[str, str]:
        """Merge query parameters from first and second authentication objects."""
        return {**self._first.params(), **self._second.params()}

    def ready(self) -> bool:
        """Indicate readiness only when both wrapped authentication objects are ready."""
        return self._first.ready() and self._second.ready()
