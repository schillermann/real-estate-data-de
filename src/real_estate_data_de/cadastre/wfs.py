"""Generic OGC WFS 2.0 source and LandValues implementation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import final

from real_estate_data_de.address.address import Address
from real_estate_data_de.address.address_point import AddressPoint
from real_estate_data_de.address.geo_point import GeoPoint
from real_estate_data_de.cadastre.land_value import (
    KnownLandValue,
    LandValue,
    UnknownLandValue,
)
from real_estate_data_de.http.endpoint import HttpEndpoint
from real_estate_data_de.http.wire_payload import WirePayload


@final
class WfsSource:
    """OGC WFS 2.0 land value layer with query and GML/XML mapping behavior."""

    def __init__(
        self,
        endpoint_url: str,
        type_name: str,
        value_tag: str,
        date_tag: str,
    ) -> None:
        self._endpoint_url = endpoint_url
        self._type_name = type_name
        self._value_tag = value_tag
        self._date_tag = date_tag

    def endpoint_url(self) -> str:
        """Return base WFS endpoint URL."""
        return self._endpoint_url

    def query_params(self, point: GeoPoint) -> Mapping[str, str]:
        """Build WFS 2.0 GetFeature parameters using EPSG:4326 lat/lon bbox."""
        bbox = point.bbox(0.0001, lat_first=True)
        return {
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeNames": self._type_name,
            "count": "1",
            "bbox": f"{bbox},urn:ogc:def:crs:EPSG::4326",
        }

    def land_value_from(self, payload: WirePayload) -> LandValue:
        """Interpret a WFS XML payload into a LandValue."""
        root = payload.xml_root()
        value_text = ""
        date_text = ""
        for element in root.iter():
            local = element.tag.split("}")[-1]
            text = (element.text or "").strip()
            if local == self._value_tag and text and not value_text:
                value_text = text
            if local == self._date_tag and text and not date_text:
                date_text = text
        if not value_text:
            return UnknownLandValue()
        return KnownLandValue(float(value_text), date_text)


@final
class WfsLandValues:
    """Queries any OGC WFS 2.0 service for standard land values (BORIS)."""

    def __init__(
        self,
        source: WfsSource,
        endpoint: HttpEndpoint,
        address_point: AddressPoint,
    ) -> None:
        self._source = source
        self._endpoint = endpoint
        self._address_point = address_point

    def at(self, address: Address) -> LandValue:
        """Resolve address to coordinates and query the WFS land value endpoint."""
        point = self._address_point.locate(address)
        if not point.known():
            return UnknownLandValue()
        payload = self._endpoint.fetch(
            self._source.endpoint_url(),
            self._source.query_params(point),
        )
        return self._source.land_value_from(payload)
