"""Address-to-coordinate resolution via HTTP and fakes."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, cast, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.address.geo_point import GeoPoint, KnownGeoPoint, UnknownGeoPoint
from real_estate_data_de.http.endpoint import HttpEndpoint


class AddressPoint(Protocol):
    """Resolves a postal address to a geographic point."""

    def locate(self, address: Address) -> GeoPoint: ...


@final
class NominatimPoint:
    """Resolves addresses via OpenStreetMap Nominatim."""

    def __init__(self, endpoint: HttpEndpoint, base_url: str) -> None:
        self._endpoint = endpoint
        self._base_url = base_url

    def locate(self, address: Address) -> GeoPoint:
        """Query Nominatim and return the first matching coordinate."""
        payload = self._endpoint.fetch(
            f"{self._base_url.rstrip('/')}/search",
            {"q": address.query(), "format": "json", "limit": "1"},
        )
        entries = payload.json_data()
        if not isinstance(entries, list) or not entries:
            return UnknownGeoPoint()
        first_item = cast(list[object], entries)[0]
        if not isinstance(first_item, dict):
            return UnknownGeoPoint()
        first = cast(dict[str, object], first_item)
        lat = first.get("lat")
        lon = first.get("lon")
        if not isinstance(lat, (str, int, float)) or not isinstance(lon, (str, int, float)):
            return UnknownGeoPoint()
        return KnownGeoPoint(float(lat), float(lon))


@final
class CachedAddressPoint:
    """Decorator caching resolved coordinates to avoid duplicate geocoding calls."""

    def __init__(self, origin: AddressPoint) -> None:
        self._origin = origin
        self._points: dict[str, GeoPoint] = {}

    def locate(self, address: Address) -> GeoPoint:
        """Return cached GeoPoint or resolve via origin and cache known results."""
        key = address.key()
        if key in self._points:
            return self._points[key]
        point = self._origin.locate(address)
        if point.known():
            self._points[key] = point
        return point


@final
class FakeAddressPoint:
    """In-memory fake for deterministic offline testing."""

    def __init__(self, points: Mapping[str, GeoPoint]) -> None:
        self._points = points

    def locate(self, address: Address) -> GeoPoint:
        """Return configured coordinate or UnknownGeoPoint."""
        return self._points.get(address.key(), UnknownGeoPoint())
