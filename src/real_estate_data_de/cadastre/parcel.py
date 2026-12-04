"""Parcel protocol, domain objects, and ValuedParcel decorator."""

from __future__ import annotations

from typing import Protocol, final

from real_estate_data_de.cadastre.land_value import LandValue, UnknownLandValue


class Parcel(Protocol):
    """Official cadastral land parcel (Flurstück)."""

    def known(self) -> bool: ...

    def identifier(self) -> str: ...

    def area_sqm(self) -> float: ...

    def land_value(self) -> LandValue: ...


@final
class KnownParcel:
    """Resolved cadastral parcel."""

    def __init__(self, identifier: str, area_sqm: float, land_value: LandValue) -> None:
        self._identifier = identifier
        self._area_sqm = area_sqm
        self._land_value = land_value

    def known(self) -> bool:
        """Indicate that parcel data is available."""
        return True

    def identifier(self) -> str:
        """Return parcel identifier (e.g. Flurstück '2/9')."""
        return self._identifier

    def area_sqm(self) -> float:
        """Return official parcel area in square meters."""
        return self._area_sqm

    def land_value(self) -> LandValue:
        """Return associated standard land value."""
        return self._land_value


@final
class UnknownParcel:
    """Null object representing an unresolved parcel."""

    def known(self) -> bool:
        """Indicate that no parcel was found."""
        return False

    def identifier(self) -> str:
        """Return empty identifier."""
        return ""

    def area_sqm(self) -> float:
        """Return neutral area."""
        return 0.0

    def land_value(self) -> LandValue:
        """Return UnknownLandValue."""
        return UnknownLandValue()


@final
class ValuedParcel:
    """Decorator attaching a LandValue to an existing Parcel without unpacking it."""

    def __init__(self, origin: Parcel, land_value: LandValue) -> None:
        self._origin = origin
        self._land_value = land_value

    def known(self) -> bool:
        """Delegate availability check to wrapped parcel."""
        return self._origin.known()

    def identifier(self) -> str:
        """Delegate parcel identifier to wrapped parcel."""
        return self._origin.identifier()

    def area_sqm(self) -> float:
        """Delegate official area to wrapped parcel."""
        return self._origin.area_sqm()

    def land_value(self) -> LandValue:
        """Return decorated standard land value."""
        return self._land_value
