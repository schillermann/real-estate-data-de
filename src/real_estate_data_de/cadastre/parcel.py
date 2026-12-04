"""Parcel protocol, domain objects, and ValuedParcel decorator."""

from __future__ import annotations

from collections.abc import Sequence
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


@final
class MergedParcel:
    """Decorator merging missing fields of a primary Parcel from a secondary Parcel."""

    def __init__(self, primary: Parcel, secondary: Parcel) -> None:
        self._primary = primary
        self._secondary = secondary

    def known(self) -> bool:
        """Indicate that at least one wrapped parcel is known."""
        return self._primary.known() or self._secondary.known()

    def identifier(self) -> str:
        """Return primary identifier when non-empty, otherwise secondary."""
        primary_id = self._primary.identifier().strip()
        if primary_id:
            return primary_id
        return self._secondary.identifier().strip()

    def area_sqm(self) -> float:
        """Return primary area when positive, otherwise secondary."""
        primary_area = self._primary.area_sqm()
        if primary_area > 0.0:
            return primary_area
        return self._secondary.area_sqm()

    def land_value(self) -> LandValue:
        """Return primary land value when known, otherwise secondary."""
        primary_value = self._primary.land_value()
        if primary_value.known():
            return primary_value
        return self._secondary.land_value()


@final
class ParcelGroup:
    """Composite decorator combining multiple parcels at one address (e.g. house + garage)."""

    def __init__(self, parcels: Sequence[Parcel]) -> None:
        self._parcels = parcels

    def known(self) -> bool:
        """Indicate that at least one parcel in the group is known."""
        return any(parcel.known() for parcel in self._parcels)

    def identifier(self) -> str:
        """Return comma-separated identifiers of all known parcels."""
        parts = [
            parcel.identifier().strip()
            for parcel in self._parcels
            if parcel.known() and parcel.identifier().strip()
        ]
        return ", ".join(parts)

    def area_sqm(self) -> float:
        """Return combined official area in square meters across all known parcels."""
        return round(sum(parcel.area_sqm() for parcel in self._parcels if parcel.known()), 2)

    def land_value(self) -> LandValue:
        """Return the first known land value within the group."""
        for parcel in self._parcels:
            if parcel.known() and parcel.land_value().known():
                return parcel.land_value()
        return UnknownLandValue()
