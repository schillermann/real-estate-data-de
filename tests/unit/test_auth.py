"""Unit tests for Phase 2 authentication objects and decorators (zero mocks)."""

from __future__ import annotations

import base64

import pytest

from real_estate_data_de import (
    ApiKeyAuth,
    BasicAuth,
    BearerAuth,
    CombinedAuth,
    OpenAuth,
    QueryKeyAuth,
    StaticToken,
    TokenAuth,
)


class RotatingToken:
    """Fake AccessToken returning successive tokens to simulate OAuth2 refresh."""

    def __init__(self, tokens: list[str]) -> None:
        self._tokens = tokens
        self._index = 0

    def value(self) -> str:
        token = self._tokens[self._index]
        self._index = min(self._index + 1, len(self._tokens) - 1)
        return token


def test_open_auth_is_always_ready_and_empty() -> None:
    auth = OpenAuth()
    assert auth.ready() is True
    assert auth.headers() == {}
    assert auth.params() == {}


def test_api_key_auth_header_and_fail_fast() -> None:
    auth = ApiKeyAuth("X-API-Key", " secret-123 ")
    assert auth.ready() is True
    assert auth.headers() == {"X-API-Key": "secret-123"}
    assert auth.params() == {}

    empty = ApiKeyAuth("X-API-Key", "   ")
    assert empty.ready() is False
    with pytest.raises(ValueError, match="ApiKeyAuth"):
        empty.headers()


def test_query_key_auth_param_and_fail_fast() -> None:
    auth = QueryKeyAuth("api_key", "key-42")
    assert auth.ready() is True
    assert auth.headers() == {}
    assert auth.params() == {"api_key": "key-42"}

    empty = QueryKeyAuth("api_key", "")
    assert empty.ready() is False
    with pytest.raises(ValueError, match="QueryKeyAuth"):
        empty.params()


def test_basic_auth_encodes_credentials_and_fails_fast() -> None:
    auth = BasicAuth("makler", "geheim:123")
    expected = base64.b64encode(b"makler:geheim:123").decode("ascii")
    assert auth.ready() is True
    assert auth.headers() == {"Authorization": f"Basic {expected}"}
    assert auth.params() == {}

    missing = BasicAuth("makler", "")
    assert missing.ready() is False
    with pytest.raises(ValueError, match="BasicAuth"):
        missing.headers()


def test_bearer_auth_and_fail_fast() -> None:
    auth = BearerAuth("tok-abc")
    assert auth.ready() is True
    assert auth.headers() == {"Authorization": "Bearer tok-abc"}
    assert auth.params() == {}

    missing = BearerAuth("  ")
    assert missing.ready() is False
    with pytest.raises(ValueError, match="BearerAuth"):
        missing.headers()


def test_token_auth_supports_static_and_dynamic_tokens() -> None:
    static = TokenAuth(StaticToken("static-tok"))
    assert static.ready() is True
    assert static.headers() == {"Authorization": "Bearer static-tok"}

    rotating = TokenAuth(RotatingToken(["first-tok", "second-tok"]))
    assert rotating.headers() == {"Authorization": "Bearer first-tok"}
    assert rotating.headers() == {"Authorization": "Bearer second-tok"}

    empty = TokenAuth(StaticToken(""))
    assert empty.ready() is False
    with pytest.raises(ValueError, match="TokenAuth"):
        empty.headers()


def test_combined_auth_merges_headers_params_and_readiness() -> None:
    combined = CombinedAuth(
        ApiKeyAuth("X-Tenant", "tenant-1"),
        QueryKeyAuth("api_key", "key-99"),
    )
    assert combined.ready() is True
    assert combined.headers() == {"X-Tenant": "tenant-1"}
    assert combined.params() == {"api_key": "key-99"}

    incomplete = CombinedAuth(
        ApiKeyAuth("X-Tenant", "tenant-1"),
        BearerAuth(""),
    )
    assert incomplete.ready() is False
