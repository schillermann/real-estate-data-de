"""Hessen Open Data source configurations (ALKIS + BORIS)."""

from __future__ import annotations

from real_estate_data_de.address.address_point import AddressPoint, CachedAddressPoint
from real_estate_data_de.cadastre.cadastre import Cadastre
from real_estate_data_de.cadastre.citation import PortalLink, TemplatePortalLink
from real_estate_data_de.cadastre.decorators import (
    CachedCadastre,
    EnrichedCadastre,
    ParcelCache,
)
from real_estate_data_de.cadastre.ogc import OgcCadastre, OgcSource
from real_estate_data_de.cadastre.region import PostalRange, Region, UnionRegion
from real_estate_data_de.cadastre.wfs import WfsLandValues, WfsSource
from real_estate_data_de.http.endpoint import HttpEndpoint
from real_estate_data_de.maps.wms import WmsSource


def hessen_alkis() -> OgcSource:
    """Return OgcSource for Hessen INSPIRE ALKIS parcels (HVBG, dl-zero-de/2.0)."""
    return OgcSource(
        endpoint_url="https://www.geoportal.hessen.de/spatial-objects/710",
        collection="cp:CadastralParcel",
        identifier_field="label",
        area_field="areaValue",
    )


def hessen_boris() -> WfsSource:
    """Return WfsSource for Hessen BORIS standard land values (HVBG, dl-zero-de/2.0)."""
    return WfsSource(
        endpoint_url="https://www.gds.hessen.de/wfs2/boris/cgi-bin/brw/2024/wfs",
        type_name="boris:BR_BodenrichtwertZonal",
        value_tag="bodenrichtwert",
        date_tag="stichtag",
    )


def hessen_wms() -> WmsSource:
    """Return WmsSource for Hessen ALKIS cadastral map snippets (HVBG)."""
    return WmsSource(
        endpoint_url="https://www.gds.hessen.de/wms2/alkis/cgi-bin/alkis/wms",
        layers="adv_alkis_flurstuecke",
    )


def hessen_region() -> Region:
    """Return postal-code Region covering Hessen."""
    return UnionRegion(PostalRange(34000, 36999), PostalRange(60000, 65999))


def hessen_portal() -> PortalLink:
    """Return PortalLink to Geoportal Hessen."""
    return TemplatePortalLink("https://www.geoportal.hessen.de/?search={query}")


def hessen_cadastre(
    endpoint: HttpEndpoint,
    address_point: AddressPoint,
    cache: ParcelCache,
) -> Cadastre:
    """Compose a cached, BORIS-enriched ALKIS Cadastre for Hessen."""
    shared_point = CachedAddressPoint(address_point)
    return CachedCadastre(
        EnrichedCadastre(
            OgcCadastre(hessen_alkis(), endpoint, shared_point),
            WfsLandValues(hessen_boris(), endpoint, shared_point),
        ),
        cache,
    )
