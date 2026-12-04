"""Generic nationwide commercial JSON Cadastre source (e.g. onmaps / DEUKOS)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import cast, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.cadastre.land_value import (
    KnownLandValue,
    LandValue,
    UnknownLandValue,
)
from real_estate_data_de.cadastre.parcel import KnownParcel, Parcel, UnknownParcel
from real_estate_data_de.http.endpoint import HttpEndpoint
from real_estate_data_de.http.wire_payload import WirePayload


@final
class JsonPath:
    """Immutable dot-separated path resolving nested values inside JSON mappings."""

    def __init__(self, dotted_path: str) -> None:
        self._dotted_path = dotted_path

    def in_data(self, data: object) -> object:
        """Traverse nested dictionaries along the dot-separated path."""
        if not self._dotted_path:
            return None
        current: object = data
        for segment in self._dotted_path.split("."):
            if not isinstance(current, dict):
                return None
            current = cast(dict[str, object], current).get(segment)
        return current

    def number_in(self, data: object) -> float | None:
        """Resolve a numeric value at this path, rejecting booleans and invalid text."""
        raw = self.in_data(data)
        if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
            return None
        try:
            return float(raw)
        except ValueError:
            return None


@final
class JsonSource:
    """Commercial JSON API parcel configuration with dot-path field mapping."""

    def __init__(
        self,
        endpoint_url: str,
        id_path: str,
        area_path: str,
        value_path: str = "",
    ) -> None:
        self._endpoint_url = endpoint_url
        self._id_path = id_path
        self._area_path = area_path
        self._value_path = value_path

    def endpoint_url(self) -> str:
        """Return commercial REST endpoint URL."""
        return self._endpoint_url

    def query_params(self, address: Address) -> Mapping[str, str]:
        """Build normalized address query parameters for commercial REST APIs."""
        return {
            "q": address.query(),
            "postal_code": address.postal_code(),
            "city": address.city(),
        }

    def parcel_from(self, payload: WirePayload) -> Parcel:
        """Interpret a commercial JSON response into a KnownParcel or UnknownParcel."""
        raw_data = payload.json_data()
        raw_id = JsonPath(self._id_path).in_data(raw_data)
        area = JsonPath(self._area_path).number_in(raw_data)
        if raw_id is None or not str(raw_id).strip() or area is None:
            return UnknownParcel()
        land_value: LandValue = UnknownLandValue()
        euro_per_sqm = JsonPath(self._value_path).number_in(raw_data)
        if euro_per_sqm is not None:
            land_value = KnownLandValue(euro_per_sqm, "")
        return KnownParcel(str(raw_id).strip(), area, land_value)


@final
class CommercialCadastre:
    """Queries a nationwide commercial JSON parcel service behind Cadastre."""

    def __init__(self, source: JsonSource, endpoint: HttpEndpoint) -> None:
        self._source = source
        self._endpoint = endpoint

    def at(self, address: Address) -> Parcel:
        """Fetch parcel data directly by Address from the commercial endpoint."""
        payload = self._endpoint.fetch(
            self._source.endpoint_url(),
            self._source.query_params(address),
        )
        return self._source.parcel_from(payload)


def onmaps_source(endpoint_url: str = "https://api.onmaps.de/v1/parcels") -> JsonSource:
    """Return JsonSource configuration for nationwide onmaps parcel lookups."""
    return JsonSource(
        endpoint_url=endpoint_url,
        id_path="parcel.identifier",
        area_path="parcel.area_sqm",
        value_path="valuation.euro_per_sqm",
    )


def deukos_source(endpoint_url: str = "https://api.deukos.de/v1/flurstueck") -> JsonSource:
    """Return JsonSource configuration for nationwide DEUKOS parcel lookups."""
    return JsonSource(
        endpoint_url=endpoint_url,
        id_path="flurstueck.kennzeichen",
        area_path="flurstueck.flaeche_qm",
        value_path="bodenrichtwert.euro_pro_qm",
    )
