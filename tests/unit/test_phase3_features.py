"""Offline unit tests for Phase 3 features using Fakes (zero mocks)."""

from __future__ import annotations

import json

import pytest

from real_estate_data_de import (
    ActiveCadastre,
    Address,
    ApiKeyAuth,
    CachedCadastre,
    CitedCadastre,
    CommercialCadastre,
    EmptyPortalLink,
    FakeAddressPoint,
    FakeCadastre,
    FakeClock,
    FakeEndpoint,
    FallbackCadastre,
    FallbackCitedCadastre,
    JsonPath,
    JsonSource,
    KnownGeoPoint,
    KnownLandValue,
    KnownParcel,
    MemoryCache,
    MemoryMetrics,
    MonotonicClock,
    OgcCadastre,
    ParcelGroup,
    RegionalCadastre,
    RegionalCitedCadastre,
    RegionalPortalLink,
    TemplatePortalLink,
    TimedCadastre,
    UnknownLandValue,
    UnknownParcel,
    WirePayload,
    deukos_source,
    hessen_alkis,
    hessen_portal,
    hessen_region,
    onmaps_source,
)
from real_estate_data_de.cadastre import (
    berlin_alkis,
    berlin_portal,
    berlin_region,
    berlin_wms,
    bw_alkis,
    bw_region,
    hamburg_alkis,
    hamburg_portal,
    hamburg_region,
    hamburg_wms,
    nrw_alkis,
    nrw_boris,
    nrw_portal,
    nrw_region,
    nrw_wms,
    rlp_alkis,
    rlp_region,
    sachsen_alkis,
    sachsen_region,
    sh_alkis,
    sh_region,
)

WIESBADEN = Address("Steubenstraße 24", "65189", "Wiesbaden")
MUENCHEN = Address("Marienplatz 1", "80331", "München")
BERLIN = Address("Unter den Linden 1", "10117", "Berlin")
HAMBURG = Address("Jungfernstieg 1", "20354", "Hamburg")
DUESSELDORF = Address("Königsallee 1", "40212", "Düsseldorf")


def test_parcel_group_combines_house_and_garage_parcels() -> None:
    house = KnownParcel("2/9", 465.0, KnownLandValue(1100.0, "2024-01-01"))
    garage = KnownParcel("2/10", 35.0, UnknownLandValue())
    group = ParcelGroup((house, UnknownParcel(), garage))

    assert group.known() is True
    assert group.identifier() == "2/9, 2/10"
    assert group.area_sqm() == 500.0
    assert group.land_value().euro_per_sqm() == 1100.0
    assert group.land_value().worth_for(group.area_sqm()) == 550000.0

    empty_group = ParcelGroup((UnknownParcel(),))
    assert empty_group.known() is False
    assert empty_group.identifier() == ""
    assert empty_group.area_sqm() == 0.0
    assert empty_group.land_value().known() is False


def test_ogc_source_returns_parcel_group_for_multiple_features() -> None:
    multi_geojson = json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {"label": "2/9", "areaValue": 465}},
                {"type": "Feature", "properties": {"label": "2/10", "areaValue": 35}},
            ],
        }
    ).encode("utf-8")
    cadastre = OgcCadastre(
        hessen_alkis(),
        FakeEndpoint({"spatial-objects/710": WirePayload(200, multi_geojson)}),
        FakeAddressPoint({WIESBADEN.key(): KnownGeoPoint(50.0826, 8.2512)}),
    )

    parcel = cadastre.at(WIESBADEN)
    assert isinstance(parcel, ParcelGroup)
    assert parcel.identifier() == "2/9, 2/10"
    assert parcel.area_sqm() == 500.0


def test_cited_cadastre_attaches_attribution_and_portal_deep_link() -> None:
    portal = RegionalPortalLink(
        (
            (hessen_region(), hessen_portal()),
            (nrw_region(), nrw_portal()),
        )
    )
    primary = CitedCadastre(
        FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())}),
        "© HVBG (dl-zero-de/2.0)",
        portal,
    )
    secondary = CitedCadastre(
        FakeCadastre({MUENCHEN.key(): KnownParcel("88/4", 540.0, UnknownLandValue())}),
        "© onmaps",
        EmptyPortalLink(),
    )
    cited = FallbackCitedCadastre(primary, secondary)

    hessen_result = cited.at(WIESBADEN)
    assert hessen_result.parcel().known() is True
    assert hessen_result.attribution() == "© HVBG (dl-zero-de/2.0)"
    assert "geoportal.hessen.de" in hessen_result.portal_url()
    assert "65189" in hessen_result.portal_url()

    bayern_result = cited.at(MUENCHEN)
    assert bayern_result.parcel().identifier() == "88/4"
    assert bayern_result.attribution() == "© onmaps"

    nrw_unknown = cited.at(DUESSELDORF)
    assert nrw_unknown.parcel().known() is False
    assert "tim-online.nrw.de" in nrw_unknown.portal_url()

    assert EmptyPortalLink().url_for(WIESBADEN) == ""
    assert "Wiesbaden" in TemplatePortalLink("https://portal.de/?q={query}").url_for(WIESBADEN)

    regional_cited = RegionalCitedCadastre(
        (
            (
                hessen_region(),
                CitedCadastre(
                    FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())}),
                    "© HVBG (dl-zero-de/2.0)",
                    hessen_portal(),
                ),
            ),
            (
                nrw_region(),
                CitedCadastre(FakeCadastre({}), "© Land NRW (dl-zero-de/2.0)", nrw_portal()),
            ),
        )
    )
    assert regional_cited.at(WIESBADEN).attribution() == "© HVBG (dl-zero-de/2.0)"
    nrw_fallback = regional_cited.at(DUESSELDORF)
    assert nrw_fallback.parcel().known() is False
    assert "tim-online.nrw.de" in nrw_fallback.portal_url()
    assert regional_cited.at(MUENCHEN).portal_url() == ""


def test_timed_cadastre_records_latency_and_hit_rate_deterministically() -> None:
    metrics = MemoryMetrics()
    assert metrics.total_calls() == 0
    assert metrics.hit_rate() == 0.0
    assert metrics.average_ms() == 0.0

    clock = FakeClock((10.0, 10.125, 20.0, 20.075))
    cadastre = TimedCadastre(
        FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())}),
        metrics,
        clock,
    )

    assert cadastre.at(WIESBADEN).known() is True
    assert cadastre.at(MUENCHEN).known() is False
    assert metrics.total_calls() == 2
    assert metrics.hit_rate() == pytest.approx(0.5)
    assert metrics.average_ms() == pytest.approx(100.0)

    with pytest.raises(RuntimeError, match="exhausted"):
        clock.now()
    assert MonotonicClock().now() > 0.0


def test_commercial_cadastre_supports_onmaps_and_deukos_json_sources() -> None:
    onmaps_body = json.dumps(
        {
            "parcel": {"identifier": "88/4", "area_sqm": 540.5},
            "valuation": {"euro_per_sqm": 2500.0},
        }
    ).encode("utf-8")
    onmaps = CommercialCadastre(
        onmaps_source(),
        FakeEndpoint({"api.onmaps.de/v1/parcels": WirePayload(200, onmaps_body)}),
    )
    parcel = onmaps.at(MUENCHEN)
    assert parcel.known() is True
    assert parcel.identifier() == "88/4"
    assert parcel.area_sqm() == 540.5
    assert parcel.land_value().euro_per_sqm() == 2500.0

    deukos_body = json.dumps(
        {"flurstueck": {"kennzeichen": "12/7", "flaeche_qm": "320"}}
    ).encode("utf-8")
    deukos = CommercialCadastre(
        deukos_source(),
        FakeEndpoint({"api.deukos.de/v1/flurstueck": WirePayload(200, deukos_body)}),
    )
    deukos_parcel = deukos.at(MUENCHEN)
    assert deukos_parcel.identifier() == "12/7"
    assert deukos_parcel.area_sqm() == 320.0
    assert deukos_parcel.land_value().known() is False

    empty = JsonSource("https://api.example/x", "a.b", "a.c").parcel_from(WirePayload(200, b"{}"))
    assert empty.known() is False

    invalid_types = json.dumps({"a": {"b": "2/9", "c": True, "d": "N/A"}}).encode("utf-8")
    assert (
        JsonSource("https://api.example/x", "a.b", "a.c", "a.d")
        .parcel_from(WirePayload(200, invalid_types))
        .known()
        is False
    )
    assert JsonPath("a.c").number_in({"a": {"c": False}}) is None
    assert JsonPath("a.d").number_in({"a": {"d": "not-a-number"}}) is None


def test_federal_state_open_data_configs_and_nationwide_composition() -> None:
    assert nrw_region().matches(DUESSELDORF) is True
    assert berlin_region().matches(BERLIN) is True
    assert hamburg_region().matches(HAMBURG) is True
    assert bw_region().matches(Address("Königstraße 1", "70173", "Stuttgart")) is True
    assert rlp_region().matches(Address("Bahnhofstraße 1", "55116", "Mainz")) is True
    assert sh_region().matches(Address("Holstenstraße 1", "24103", "Kiel")) is True
    assert sachsen_region().matches(Address("Prager Straße 1", "01069", "Dresden")) is True

    assert "ogc-api.nrw.de" in nrw_alkis().items_url()
    assert "wfs.nrw.de" in nrw_boris().endpoint_url()
    assert "wms.nrw.de" in nrw_wms().endpoint_url()
    assert "gdi.berlin.de" in berlin_alkis().items_url()
    assert "gdi.berlin.de" in berlin_wms().endpoint_url()
    assert "fbinter.stadt-berlin.de" in berlin_portal().url_for(BERLIN)
    assert "api.hamburg.de" in hamburg_alkis().items_url()
    assert "geodienste.hamburg.de" in hamburg_wms().endpoint_url()
    assert "geoportal-hamburg.de" in hamburg_portal().url_for(HAMBURG)
    assert "lgl-bw.de" in bw_alkis().items_url()
    assert "geoportal.rlp.de" in rlp_alkis().items_url()
    assert "gdi-sh.de" in sh_alkis().items_url()
    assert "geodienste.sachsen.de" in sachsen_alkis().items_url()

    metrics = MemoryMetrics()
    commercial_auth = ApiKeyAuth("X-API-Key", "live-key")
    onmaps_body = json.dumps(
        {
            "parcel": {"identifier": "88/4", "area_sqm": 540},
            "valuation": {"euro_per_sqm": 2500},
        }
    ).encode("utf-8")
    nationwide = TimedCadastre(
        CachedCadastre(
            FallbackCadastre(
                RegionalCadastre(
                    (
                        (
                            hessen_region(),
                            FakeCadastre(
                                {WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())}
                            ),
                        ),
                    )
                ),
                ActiveCadastre(
                    CommercialCadastre(
                        onmaps_source(),
                        FakeEndpoint({"api.onmaps.de/v1/parcels": WirePayload(200, onmaps_body)}),
                    ),
                    commercial_auth,
                ),
            ),
            MemoryCache(),
        ),
        metrics,
        FakeClock((1.0, 1.05, 2.0, 2.15)),
    )

    assert nationwide.at(WIESBADEN).identifier() == "2/9"
    assert nationwide.at(MUENCHEN).identifier() == "88/4"
    assert metrics.total_calls() == 2
    assert metrics.hit_rate() == pytest.approx(1.0)
