"""Open Data source configurations for additional German federal states."""

from __future__ import annotations

from real_estate_data_de.cadastre.citation import PortalLink, TemplatePortalLink
from real_estate_data_de.cadastre.ogc import OgcSource
from real_estate_data_de.cadastre.region import PostalRange, Region, UnionRegion
from real_estate_data_de.cadastre.wfs import WfsSource
from real_estate_data_de.maps.wms import WmsSource


def nrw_alkis() -> OgcSource:
    """Return OgcSource for NRW OpenGeodata ALKIS parcels (dl-zero-de/2.0)."""
    return OgcSource(
        endpoint_url="https://ogc-api.nrw.de/lik/v1",
        collection="flurstueck",
        identifier_field="flurstueckskennzeichen",
        area_field="amtlicheflaeche",
    )


def nrw_boris() -> WfsSource:
    """Return WfsSource for NRW BORIS standard land values (dl-zero-de/2.0)."""
    return WfsSource(
        endpoint_url="https://www.wfs.nrw.de/geobasis/wfs_nw_boris_brw",
        type_name="brw:Bodenrichtwert",
        value_tag="bodenrichtwert",
        date_tag="stichtag",
    )


def nrw_wms() -> WmsSource:
    """Return WmsSource for NRW ALKIS cadastral map snippets."""
    return WmsSource(
        endpoint_url="https://www.wms.nrw.de/geobasis/wms_nw_alkis",
        layers="adv_alkis_flurstuecke",
    )


def nrw_region() -> Region:
    """Return postal-code Region covering Nordrhein-Westfalen."""
    return UnionRegion(
        UnionRegion(PostalRange(32000, 33999), PostalRange(40000, 48999)),
        PostalRange(50000, 53999),
    )


def nrw_portal() -> PortalLink:
    """Return PortalLink to TIM-online NRW."""
    return TemplatePortalLink("https://www.tim-online.nrw.de/tim-online2/?q={query}")


def berlin_alkis() -> OgcSource:
    """Return OgcSource for Berlin Geoportal ALKIS parcels (dl-de/zero-2-0)."""
    return OgcSource(
        endpoint_url="https://gdi.berlin.de/services/oaf/alkis_flurstuecke",
        collection="flurstuecke",
        identifier_field="fsk",
        area_field="afl",
    )


def berlin_wms() -> WmsSource:
    """Return WmsSource for Berlin ALKIS cadastral map snippets."""
    return WmsSource(
        endpoint_url="https://gdi.berlin.de/services/wms/alkis",
        layers="flurstuecke",
    )


def berlin_region() -> Region:
    """Return postal-code Region covering Berlin."""
    return PostalRange(10115, 14199)


def berlin_portal() -> PortalLink:
    """Return PortalLink to Geoportal Berlin."""
    return TemplatePortalLink("https://fbinter.stadt-berlin.de/fb/?q={query}")


def hamburg_alkis() -> OgcSource:
    """Return OgcSource for Hamburg ALKIS parcels (dl-de/by-2-0)."""
    return OgcSource(
        endpoint_url="https://api.hamburg.de/datasets/v1/alkis_flurstuecke",
        collection="flurstuecke",
        identifier_field="flurstuecksnummer",
        area_field="amtliche_flaeche",
    )


def hamburg_wms() -> WmsSource:
    """Return WmsSource for Hamburg ALKIS cadastral map snippets."""
    return WmsSource(
        endpoint_url="https://geodienste.hamburg.de/HH_WMS_ALKIS_Basiskarte",
        layers="flurstuecke",
    )


def hamburg_region() -> Region:
    """Return postal-code Region covering Hamburg."""
    return PostalRange(20001, 22769)


def hamburg_portal() -> PortalLink:
    """Return PortalLink to Geoportal Hamburg."""
    return TemplatePortalLink("https://geoportal-hamburg.de/geo-online/?query={query}")


def bw_alkis() -> OgcSource:
    """Return OgcSource for Baden-Württemberg LGL ALKIS parcels."""
    return OgcSource(
        endpoint_url="https://owsproxy.lgl-bw.de/owsproxy/oaf/alkis",
        collection="flurstueck",
        identifier_field="flurstuecksnummer",
        area_field="amtlicheflaeche",
    )


def bw_region() -> Region:
    """Return postal-code Region covering Baden-Württemberg."""
    return UnionRegion(PostalRange(68000, 79999), PostalRange(88000, 89999))


def rlp_alkis() -> OgcSource:
    """Return OgcSource for Rheinland-Pfalz GeoBasis-RP ALKIS parcels."""
    return OgcSource(
        endpoint_url="https://www.geoportal.rlp.de/spatial-objects/alkis",
        collection="cp:CadastralParcel",
        identifier_field="label",
        area_field="areaValue",
    )


def rlp_region() -> Region:
    """Return postal-code Region covering Rheinland-Pfalz."""
    return UnionRegion(PostalRange(54000, 56999), PostalRange(66849, 67999))


def sh_alkis() -> OgcSource:
    """Return OgcSource for Schleswig-Holstein LVermGeo ALKIS parcels."""
    return OgcSource(
        endpoint_url="https://service.gdi-sh.de/oaf/alkis",
        collection="flurstueck",
        identifier_field="flurstueckskennzeichen",
        area_field="amtlicheflaeche",
    )


def sh_region() -> Region:
    """Return postal-code Region covering Schleswig-Holstein."""
    return PostalRange(22800, 25999)


def sachsen_alkis() -> OgcSource:
    """Return OgcSource for Sachsen GeoSN ALKIS parcels."""
    return OgcSource(
        endpoint_url="https://geodienste.sachsen.de/oaf/alkis",
        collection="flurstueck",
        identifier_field="flurstueckskennzeichen",
        area_field="amtlicheflaeche",
    )


def sachsen_region() -> Region:
    """Return postal-code Region covering Sachsen."""
    return UnionRegion(PostalRange(1001, 4999), PostalRange(8000, 9999))
