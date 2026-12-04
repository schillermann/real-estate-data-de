"""Generic OGC WMS 1.3.0 GetMap source and ParcelMaps implementation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import final

from real_estate_data_de.address.address import Address
from real_estate_data_de.address.address_point import AddressPoint
from real_estate_data_de.address.geo_point import GeoPoint
from real_estate_data_de.http.endpoint import HttpEndpoint
from real_estate_data_de.http.wire_payload import WirePayload
from real_estate_data_de.maps.parcel_map import EmptyMap, ParcelMap, PngMap

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@final
class WmsSource:
    """OGC WMS 1.3.0 layer configuration with GetMap query and PNG validation."""

    def __init__(
        self,
        endpoint_url: str,
        layers: str,
        size: int = 800,
        delta: float = 0.0005,
    ) -> None:
        self._endpoint_url = endpoint_url
        self._layers = layers
        self._size = size
        self._delta = delta

    def endpoint_url(self) -> str:
        """Return base WMS endpoint URL."""
        return self._endpoint_url

    def query_params(self, point: GeoPoint) -> Mapping[str, str]:
        """Build OGC WMS 1.3.0 GetMap parameters centered on the coordinate."""
        if self._size <= 0:
            raise ValueError("WmsSource requires positive size in pixels")
        if self._delta <= 0.0:
            raise ValueError("WmsSource requires positive bounding-box delta")
        pixels = str(self._size)
        return {
            "service": "WMS",
            "version": "1.3.0",
            "request": "GetMap",
            "layers": self._layers,
            "styles": "",
            "crs": "EPSG:4326",
            "bbox": point.bbox(self._delta, lat_first=True),
            "width": pixels,
            "height": pixels,
            "format": "image/png",
            "transparent": "TRUE",
        }

    def map_from(self, payload: WirePayload) -> ParcelMap:
        """Interpret a WMS response payload into a PngMap or EmptyMap."""
        raw = bytes(payload)
        if not raw.startswith(PNG_SIGNATURE):
            return EmptyMap()
        return PngMap(raw)


@final
class WmsParcelMap:
    """Queries any OGC WMS 1.3.0 service for PNG cadastral map snippets."""

    def __init__(
        self,
        source: WmsSource,
        endpoint: HttpEndpoint,
        address_point: AddressPoint,
    ) -> None:
        self._source = source
        self._endpoint = endpoint
        self._address_point = address_point

    def at(self, address: Address) -> ParcelMap:
        """Resolve address to coordinates and request a WMS GetMap PNG snippet."""
        point = self._address_point.locate(address)
        if not point.known():
            return EmptyMap()
        payload = self._endpoint.fetch(
            self._source.endpoint_url(),
            self._source.query_params(point),
        )
        return self._source.map_from(payload)
