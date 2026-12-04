"""Composable ParcelMaps decorators following Elegant Objects."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.auth.request_auth import RequestAuth
from real_estate_data_de.cadastre.region import Region
from real_estate_data_de.maps.parcel_map import EmptyMap, ParcelMap, ParcelMaps


class MapCache(Protocol):
    """Cache contract for storing and recalling rendered parcel maps."""

    def remember(self, key: str, parcel_map: ParcelMap) -> None: ...

    def recall(self, key: str) -> ParcelMap: ...


@final
class MemoryMapCache:
    """Simple in-memory MapCache for process-local map caching."""

    def __init__(self) -> None:
        self._entries: dict[str, ParcelMap] = {}

    def remember(self, key: str, parcel_map: ParcelMap) -> None:
        """Store a parcel map under the normalized address key."""
        self._entries[key] = parcel_map

    def recall(self, key: str) -> ParcelMap:
        """Return cached parcel map or EmptyMap on cache miss."""
        return self._entries.get(key, EmptyMap())


@final
class FallbackParcelMaps:
    """Decorator falling back to a secondary ParcelMaps when primary returns EmptyMap."""

    def __init__(self, primary: ParcelMaps, secondary: ParcelMaps) -> None:
        self._primary = primary
        self._secondary = secondary

    def at(self, address: Address) -> ParcelMap:
        """Query primary map source and fall back to secondary when empty."""
        parcel_map = self._primary.at(address)
        if parcel_map.present():
            return parcel_map
        return self._secondary.at(address)


@final
class RegionalParcelMaps:
    """Decorator routing map lookups to matching regional ParcelMaps sources."""

    def __init__(self, routes: Sequence[tuple[Region, ParcelMaps]]) -> None:
        self._routes = routes

    def at(self, address: Address) -> ParcelMap:
        """Query matching regional map sources in order until a map is present."""
        for region, source in self._routes:
            if region.matches(address):
                parcel_map = source.at(address)
                if parcel_map.present():
                    return parcel_map
        return EmptyMap()


@final
class CachedParcelMaps:
    """Decorator caching present parcel maps to avoid redundant WMS calls."""

    def __init__(self, origin: ParcelMaps, cache: MapCache) -> None:
        self._origin = origin
        self._cache = cache

    def at(self, address: Address) -> ParcelMap:
        """Return cached map if present, otherwise fetch and cache present maps."""
        key = address.key()
        cached = self._cache.recall(key)
        if cached.present():
            return cached
        parcel_map = self._origin.at(address)
        if parcel_map.present():
            self._cache.remember(key, parcel_map)
        return parcel_map


@final
class ActiveParcelMaps:
    """Decorator activating a ParcelMaps source only when RequestAuth is ready."""

    def __init__(self, origin: ParcelMaps, auth: RequestAuth) -> None:
        self._origin = origin
        self._auth = auth

    def at(self, address: Address) -> ParcelMap:
        """Delegate to origin only when authentication is ready, else EmptyMap."""
        if not self._auth.ready():
            return EmptyMap()
        return self._origin.at(address)
