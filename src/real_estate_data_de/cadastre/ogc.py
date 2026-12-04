"""Generic OGC API Features source and Cadastre implementation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.address.address_point import AddressPoint
from real_estate_data_de.address.geo_point import GeoPoint
from real_estate_data_de.cadastre.land_value import UnknownLandValue
from real_estate_data_de.cadastre.parcel import (
    KnownParcel,
    Parcel,
    ParcelGroup,
    UnknownParcel,
)
from real_estate_data_de.http.endpoint import HttpEndpoint
from real_estate_data_de.http.wire_payload import WirePayload


@final
class OgcSource:
    """OGC API Features parcel collection with query and GeoJSON mapping behavior."""

    def __init__(
        self,
        endpoint_url: str,
        collection: str,
        identifier_field: str,
        area_field: str,
    ) -> None:
        self._endpoint_url = endpoint_url
        self._collection = collection
        self._identifier_field = identifier_field
        self._area_field = area_field

    def items_url(self) -> str:
        """Return OGC API Features items URL for the configured collection."""
        return f"{self._endpoint_url.rstrip('/')}/collections/{self._collection}/items"

    def query_params(self, point: GeoPoint) -> Mapping[str, str]:
        """Build OGC API Features bounding-box query parameters around a coordinate."""
        return {"bbox": point.bbox(0.00001), "limit": "5", "f": "json"}

    def parcel_from(self, payload: WirePayload) -> Parcel:
        """Interpret a GeoJSON FeatureCollection payload into a Parcel or ParcelGroup."""
        raw_data = payload.json_data()
        if not isinstance(raw_data, dict):
            return UnknownParcel()
        data = cast(dict[str, object], raw_data)
        raw_features = data.get("features")
        if not isinstance(raw_features, list) or not raw_features:
            return UnknownParcel()
        parcels: list[Parcel] = []
        for feature in cast(list[object], raw_features):
            if not isinstance(feature, dict):
                continue
            raw_props = cast(dict[str, object], feature).get("properties")
            if not isinstance(raw_props, dict):
                continue
            props = cast(dict[str, object], raw_props)
            raw_id = props.get(self._identifier_field)
            raw_area = props.get(self._area_field)
            if (
                raw_id is None
                or not str(raw_id).strip()
                or isinstance(raw_area, bool)
                or not isinstance(raw_area, (int, float, str))
            ):
                continue
            try:
                area = float(raw_area)
            except ValueError:
                continue
            parcels.append(KnownParcel(str(raw_id).strip(), area, UnknownLandValue()))
        if not parcels:
            return UnknownParcel()
        if len(parcels) == 1:
            return parcels[0]
        return ParcelGroup(tuple(parcels))


@final
class OgcCadastre:
    """Queries any OGC API Features cadastral service using an OgcSource."""

    def __init__(
        self,
        source: OgcSource,
        endpoint: HttpEndpoint,
        address_point: AddressPoint,
    ) -> None:
        self._source = source
        self._endpoint = endpoint
        self._address_point = address_point

    def at(self, address: Address) -> Parcel:
        """Resolve address to coordinates and query the OGC API Features endpoint."""
        point = self._address_point.locate(address)
        if not point.known():
            return UnknownParcel()
        payload = self._endpoint.fetch(
            self._source.items_url(),
            self._source.query_params(point),
        )
        return self._source.parcel_from(payload)
