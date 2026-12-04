"""Composable Cadastre decorators following Elegant Objects."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.auth.request_auth import RequestAuth
from real_estate_data_de.cadastre.cadastre import Cadastre, LandValues
from real_estate_data_de.cadastre.parcel import (
    MergedParcel,
    Parcel,
    UnknownParcel,
    ValuedParcel,
)
from real_estate_data_de.cadastre.region import Region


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


@final
class ActiveCadastre:
    """Decorator activating a Cadastre only when its RequestAuth has credentials."""

    def __init__(self, origin: Cadastre, auth: RequestAuth) -> None:
        self._origin = origin
        self._auth = auth

    def at(self, address: Address) -> Parcel:
        """Delegate to origin only when authentication is ready, else UnknownParcel."""
        if not self._auth.ready():
            return UnknownParcel()
        return self._origin.at(address)


@final
class RegionalCadastre:
    """Decorator routing address lookups to matching regional Cadastre sources."""

    def __init__(self, routes: Sequence[tuple[Region, Cadastre]]) -> None:
        self._routes = routes

    def at(self, address: Address) -> Parcel:
        """Query matching regional cadastres in order until a known parcel is found."""
        for region, cadastre in self._routes:
            if region.matches(address):
                parcel = cadastre.at(address)
                if parcel.known():
                    return parcel
        return UnknownParcel()


@final
class MergedCadastre:
    """Decorator merging partial Parcel data from multiple Cadastre sources."""

    def __init__(self, sources: Sequence[Cadastre]) -> None:
        self._sources = sources

    def at(self, address: Address) -> Parcel:
        """Query sources in order and merge partial Parcel data via MergedParcel."""
        merged: Parcel = UnknownParcel()
        for source in self._sources:
            candidate = source.at(address)
            if not candidate.known():
                continue
            merged = MergedParcel(merged, candidate) if merged.known() else candidate
            if (
                merged.identifier().strip()
                and merged.area_sqm() > 0.0
                and merged.land_value().known()
            ):
                return merged
        return merged
