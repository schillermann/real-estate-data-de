"""Cadastre and LandValues protocols with colocated Fakes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.cadastre.land_value import LandValue, UnknownLandValue
from real_estate_data_de.cadastre.parcel import Parcel, UnknownParcel


class Cadastre(Protocol):
    """Queries official parcel information for a given address."""

    def at(self, address: Address) -> Parcel: ...


class LandValues(Protocol):
    """Queries standard land values (Bodenrichtwerte) for a given address."""

    def at(self, address: Address) -> LandValue: ...


@final
class FakeCadastre:
    """In-memory fake Cadastre for fast, deterministic offline tests."""

    def __init__(self, parcels: Mapping[str, Parcel]) -> None:
        self._parcels = parcels

    def at(self, address: Address) -> Parcel:
        """Return configured Parcel or UnknownParcel."""
        return self._parcels.get(address.key(), UnknownParcel())


@final
class FakeLandValues:
    """In-memory fake LandValues for fast, deterministic offline tests."""

    def __init__(self, values: Mapping[str, LandValue]) -> None:
        self._values = values

    def at(self, address: Address) -> LandValue:
        """Return configured LandValue or UnknownLandValue."""
        return self._values.get(address.key(), UnknownLandValue())
