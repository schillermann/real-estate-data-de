"""Land value (Bodenrichtwert) protocol and domain objects."""

from __future__ import annotations

from typing import Protocol, final


class LandValue(Protocol):
    """Official standard land value (Bodenrichtwert)."""

    def known(self) -> bool: ...

    def euro_per_sqm(self) -> float: ...

    def reference_date(self) -> str: ...

    def worth_for(self, area_sqm: float) -> float: ...


@final
class KnownLandValue:
    """Resolved standard land value with valuation behavior."""

    def __init__(self, euro_per_sqm: float, reference_date: str) -> None:
        self._euro_per_sqm = euro_per_sqm
        self._reference_date = reference_date

    def known(self) -> bool:
        """Indicate that a land value is available."""
        return True

    def euro_per_sqm(self) -> float:
        """Return EUR per square meter."""
        return self._euro_per_sqm

    def reference_date(self) -> str:
        """Return valuation reference date (Stichtag)."""
        return self._reference_date

    def worth_for(self, area_sqm: float) -> float:
        """Calculate total land worth in EUR for a given parcel area."""
        return round(self._euro_per_sqm * area_sqm, 2)


@final
class UnknownLandValue:
    """Null object representing an unavailable standard land value."""

    def known(self) -> bool:
        """Indicate that no land value is available."""
        return False

    def euro_per_sqm(self) -> float:
        """Return neutral value."""
        return 0.0

    def reference_date(self) -> str:
        """Return empty reference date."""
        return ""

    def worth_for(self, area_sqm: float) -> float:
        """Return neutral worth."""
        return 0.0
