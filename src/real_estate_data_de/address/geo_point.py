"""Geographic coordinate contracts and value objects."""

from __future__ import annotations

from typing import Protocol, final


class GeoPoint(Protocol):
    """WGS84 geographic coordinate."""

    def known(self) -> bool: ...

    def latitude(self) -> float: ...

    def longitude(self) -> float: ...

    def bbox(self, delta: float, lat_first: bool = False) -> str: ...


@final
class KnownGeoPoint:
    """Resolved WGS84 coordinate."""

    def __init__(self, latitude: float, longitude: float) -> None:
        self._latitude = latitude
        self._longitude = longitude

    def known(self) -> bool:
        """Indicate that coordinates are available."""
        return True

    def latitude(self) -> float:
        """Return WGS84 latitude."""
        return self._latitude

    def longitude(self) -> float:
        """Return WGS84 longitude."""
        return self._longitude

    def bbox(self, delta: float, lat_first: bool = False) -> str:
        """Return bounding box string around this point (lon/lat or lat/lon)."""
        min_lon = self._longitude - delta
        min_lat = self._latitude - delta
        max_lon = self._longitude + delta
        max_lat = self._latitude + delta
        if lat_first:
            return f"{min_lat},{min_lon},{max_lat},{max_lon}"
        return f"{min_lon},{min_lat},{max_lon},{max_lat}"


@final
class UnknownGeoPoint:
    """Null object representing an unresolved geographic coordinate."""

    def known(self) -> bool:
        """Indicate that no coordinates are available."""
        return False

    def latitude(self) -> float:
        """Return neutral latitude."""
        return 0.0

    def longitude(self) -> float:
        """Return neutral longitude."""
        return 0.0

    def bbox(self, delta: float, lat_first: bool = False) -> str:
        """Return empty bounding box."""
        return ""
