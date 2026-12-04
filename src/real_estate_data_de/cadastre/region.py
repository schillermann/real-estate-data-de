"""Region contracts and postal-code matching decorators for German addresses."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, final

from real_estate_data_de.address.address import Address


class Region(Protocol):
    """Geographic region deciding whether a German Address belongs to it."""

    def matches(self, address: Address) -> bool: ...


@final
class PostalPrefix:
    """Region matching addresses whose postal code starts with any given prefix."""

    def __init__(self, prefixes: Sequence[str]) -> None:
        self._prefixes = prefixes

    def matches(self, address: Address) -> bool:
        """Return True when the normalized postal code starts with a configured prefix."""
        postal = address.postal_code()
        return any(
            cleaned != "" and postal.startswith(cleaned)
            for cleaned in (prefix.strip() for prefix in self._prefixes)
        )


@final
class PostalRange:
    """Region matching addresses whose 5-digit German postal code lies in [start, end]."""

    def __init__(self, start: int, end: int) -> None:
        self._start = start
        self._end = end

    def matches(self, address: Address) -> bool:
        """Return True when postal code is a 5-digit integer within the inclusive range."""
        if self._start > self._end:
            raise ValueError("PostalRange requires start <= end")
        postal = address.postal_code()
        if len(postal) != 5 or not postal.isascii() or not postal.isdigit():
            return False
        code = int(postal)
        return self._start <= code <= self._end


@final
class UnionRegion:
    """Decorator combining two Regions so an address matches if either matches."""

    def __init__(self, first: Region, second: Region) -> None:
        self._first = first
        self._second = second

    def matches(self, address: Address) -> bool:
        """Return True when first or second region matches the address."""
        return self._first.matches(address) or self._second.matches(address)
