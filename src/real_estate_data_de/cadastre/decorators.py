"""Composable Cadastre decorators following Elegant Objects."""

from __future__ import annotations

from typing import Protocol, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.cadastre.cadastre import Cadastre, LandValues
from real_estate_data_de.cadastre.parcel import Parcel, UnknownParcel, ValuedParcel


class ParcelCache(Protocol):
    """Cache contract for storing and recalling resolved parcels."""

    def remember(self, key: str, parcel: Parcel) -> None: ...

    def recall(self, key: str) -> Parcel: ...


@final
class MemoryCache:
    """Simple in-memory ParcelCache for process-local caching."""

    def __init__(self) -> None:
        self._entries: dict[str, Parcel] = {}

    def remember(self, key: str, parcel: Parcel) -> None:
        """Store a parcel under the given normalized address key."""
        self._entries[key] = parcel

    def recall(self, key: str) -> Parcel:
        """Return cached parcel or UnknownParcel on cache miss."""
        return self._entries.get(key, UnknownParcel())


@final
class EnrichedCadastre:
    """Decorator enriching known parcels with land values from a LandValues source."""

    def __init__(self, origin: Cadastre, land_values: LandValues) -> None:
        self._origin = origin
        self._land_values = land_values

    def at(self, address: Address) -> Parcel:
        """Query parcel and attach standard land value when both are known."""
        parcel = self._origin.at(address)
        if not parcel.known():
            return parcel
        value = self._land_values.at(address)
        if not value.known():
            return parcel
        return ValuedParcel(parcel, value)


@final
class FallbackCadastre:
    """Decorator falling back to a secondary Cadastre when primary returns UnknownParcel."""

    def __init__(self, primary: Cadastre, secondary: Cadastre) -> None:
        self._primary = primary
        self._secondary = secondary

    def at(self, address: Address) -> Parcel:
        """Query primary cadastre and fall back to secondary if unknown."""
        parcel = self._primary.at(address)
        if parcel.known():
            return parcel
        return self._secondary.at(address)


@final
class CachedCadastre:
    """Decorator caching resolved parcels to avoid redundant API calls."""

    def __init__(self, origin: Cadastre, cache: ParcelCache) -> None:
        self._origin = origin
        self._cache = cache

    def at(self, address: Address) -> Parcel:
        """Return cached parcel if present, otherwise fetch and cache known results."""
        key = address.key()
        cached = self._cache.recall(key)
        if cached.known():
            return cached
        parcel = self._origin.at(address)
        if parcel.known():
            self._cache.remember(key, parcel)
        return parcel
