"""ParcelMap and ParcelMaps protocols, domain objects, and colocated Fake."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, final

from real_estate_data_de.address.address import Address


class ParcelMap(Protocol):
    """Rendered cadastral map snippet (Flurkarte)."""

    def present(self) -> bool: ...

    def png_bytes(self) -> bytes: ...

    def mime_type(self) -> str: ...


class ParcelMaps(Protocol):
    """Queries cadastral map snippets (Flurkarten) for a given address."""

    def at(self, address: Address) -> ParcelMap: ...


@final
class PngMap:
    """Resolved PNG cadastral map snippet."""

    def __init__(self, content: bytes) -> None:
        self._content = content

    def present(self) -> bool:
        """Indicate that non-empty PNG map bytes are available."""
        return len(self._content) > 0

    def png_bytes(self) -> bytes:
        """Return raw PNG image bytes."""
        return self._content

    def mime_type(self) -> str:
        """Return PNG MIME type when content is present."""
        return "image/png" if self._content else ""


@final
class EmptyMap:
    """Null object representing an unavailable cadastral map snippet."""

    def present(self) -> bool:
        """Indicate that no map image is available."""
        return False

    def png_bytes(self) -> bytes:
        """Return empty bytes."""
        return b""

    def mime_type(self) -> str:
        """Return empty MIME type."""
        return ""


@final
class FakeParcelMaps:
    """In-memory fake ParcelMaps for fast, deterministic offline tests."""

    def __init__(self, maps: Mapping[str, ParcelMap]) -> None:
        self._maps = maps

    def at(self, address: Address) -> ParcelMap:
        """Return configured ParcelMap or EmptyMap."""
        return self._maps.get(address.key(), EmptyMap())
