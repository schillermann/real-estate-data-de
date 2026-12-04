"""Offline unit tests for Phase 3 maps/ package using Fakes (zero mocks)."""

from __future__ import annotations

import pytest

from real_estate_data_de import (
    ActiveParcelMaps,
    Address,
    ApiKeyAuth,
    CachedParcelMaps,
    EmptyMap,
    FakeAddressPoint,
    FakeEndpoint,
    FakeParcelMaps,
    FallbackParcelMaps,
    KnownGeoPoint,
    MemoryMapCache,
    ParcelMap,
    ParcelMaps,
    PngMap,
    PostalPrefix,
    RegionalParcelMaps,
    WirePayload,
    WmsParcelMap,
    WmsSource,
    hessen_wms,
)

WIESBADEN = Address("Steubenstraße 24", "65189", "Wiesbaden")
DUESSELDORF = Address("Königsallee 1", "40212", "Düsseldorf")
MUENCHEN = Address("Marienplatz 1", "80331", "München")
SAMPLE_PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDRfake-png-bytes"


class CountingParcelMaps:
    """Test-only fake counting how many times the wrapped ParcelMaps is called."""

    def __init__(self, origin: ParcelMaps) -> None:
        self._origin = origin
        self.calls = 0

    def at(self, address: Address) -> ParcelMap:
        self.calls += 1
        return self._origin.at(address)


def test_png_map_and_empty_map_contracts() -> None:
    png = PngMap(SAMPLE_PNG)
    assert png.present() is True
    assert png.png_bytes() == SAMPLE_PNG
    assert png.mime_type() == "image/png"

    blank_png = PngMap(b"")
    assert blank_png.present() is False
    assert blank_png.mime_type() == ""

    empty = EmptyMap()
    assert empty.present() is False
    assert empty.png_bytes() == b""
    assert empty.mime_type() == ""


def test_wms_source_builds_getmap_params_and_validates_png_signature() -> None:
    source = hessen_wms()
    point = KnownGeoPoint(50.0826, 8.2512)
    params = source.query_params(point)

    assert params["service"] == "WMS"
    assert params["version"] == "1.3.0"
    assert params["request"] == "GetMap"
    assert params["crs"] == "EPSG:4326"
    assert params["format"] == "image/png"
    assert params["layers"] == "adv_alkis_flurstuecke"
    assert params["bbox"].startswith("50.0821,8.2507,")

    valid_map = source.map_from(WirePayload(200, SAMPLE_PNG))
    assert valid_map.present() is True
    assert valid_map.png_bytes() == SAMPLE_PNG

    xml_exception = WirePayload(200, b"<ServiceExceptionReport>Error</ServiceExceptionReport>")
    assert source.map_from(xml_exception).present() is False


def test_wms_parcel_map_fetches_png_and_handles_unknown_address() -> None:
    endpoint = FakeEndpoint({"gds.hessen.de/wms2/alkis": WirePayload(200, SAMPLE_PNG)})
    locator = FakeAddressPoint({WIESBADEN.key(): KnownGeoPoint(50.0826, 8.2512)})
    maps = WmsParcelMap(hessen_wms(), endpoint, locator)

    found = maps.at(WIESBADEN)
    assert found.present() is True
    assert found.mime_type() == "image/png"
    assert found.png_bytes() == SAMPLE_PNG

    missing = maps.at(MUENCHEN)
    assert missing.present() is False


def test_map_decorators_compose_cache_fallback_and_region() -> None:
    hessen = CountingParcelMaps(FakeParcelMaps({WIESBADEN.key(): PngMap(SAMPLE_PNG)}))
    nrw = CountingParcelMaps(FakeParcelMaps({DUESSELDORF.key(): PngMap(SAMPLE_PNG)}))
    commercial = CountingParcelMaps(FakeParcelMaps({MUENCHEN.key(): PngMap(SAMPLE_PNG)}))

    maps = CachedParcelMaps(
        FallbackParcelMaps(
            RegionalParcelMaps(
                (
                    (PostalPrefix(("65",)), hessen),
                    (PostalPrefix(("40",)), nrw),
                )
            ),
            commercial,
        ),
        MemoryMapCache(),
    )

    assert maps.at(WIESBADEN).present() is True
    assert maps.at(WIESBADEN).present() is True
    assert hessen.calls == 1
    assert nrw.calls == 0
    assert commercial.calls == 0

    assert maps.at(MUENCHEN).present() is True
    assert maps.at(MUENCHEN).present() is True
    assert commercial.calls == 1

    unknown_addr = Address("Unbekannt 1", "99999", "Nirgendwo")
    assert maps.at(unknown_addr).present() is False
    assert maps.at(unknown_addr).present() is False
    assert commercial.calls == 3


def test_custom_wms_source_size_and_delta() -> None:
    source = WmsSource("https://wms.example/map", "parcels,boris", size=1024, delta=0.001)
    params = source.query_params(KnownGeoPoint(52.52, 13.405))
    assert source.endpoint_url() == "https://wms.example/map"
    assert params["width"] == "1024"
    assert params["height"] == "1024"
    assert params["layers"] == "parcels,boris"

    with pytest.raises(ValueError, match="positive size"):
        WmsSource("https://wms.example/map", "parcels", size=0).query_params(
            KnownGeoPoint(52.52, 13.405)
        )
    with pytest.raises(ValueError, match="positive bounding-box delta"):
        WmsSource("https://wms.example/map", "parcels", delta=0.0).query_params(
            KnownGeoPoint(52.52, 13.405)
        )


def test_active_parcel_maps_skips_origin_when_auth_not_ready() -> None:
    origin = CountingParcelMaps(FakeParcelMaps({MUENCHEN.key(): PngMap(SAMPLE_PNG)}))

    inactive = ActiveParcelMaps(origin, ApiKeyAuth("X-API-Key", ""))
    assert inactive.at(MUENCHEN).present() is False
    assert origin.calls == 0

    active = ActiveParcelMaps(origin, ApiKeyAuth("X-API-Key", "secret"))
    assert active.at(MUENCHEN).present() is True
    assert origin.calls == 1
