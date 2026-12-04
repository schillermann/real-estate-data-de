"""Address domain object."""

from __future__ import annotations

from typing import final


@final
class Address:
    """Immutable postal address in Germany."""

    def __init__(self, street: str, postal_code: str, city: str) -> None:
        self._street = street
        self._postal_code = postal_code
        self._city = city

    def query(self) -> str:
        """Return formatted address string for geocoding."""
        street = self._street.strip()
        postal = self._postal_code.strip()
        city = self._city.strip()
        if not street or not postal or not city:
            raise ValueError("Address requires non-empty street, postal_code, and city")
        return f"{street}, {postal} {city}"

    def key(self) -> str:
        """Return normalized lookup key."""
        return self.query().lower()

    def postal_code(self) -> str:
        """Return normalized German postal code."""
        return self._postal_code.strip()

    def city(self) -> str:
        """Return normalized city name."""
        return self._city.strip()
