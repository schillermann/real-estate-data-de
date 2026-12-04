"""Offline unit tests for the Hessen MVP using Fakes (zero mocks)."""

from __future__ import annotations

import json

import pytest

from real_estate_data_de import (
    Address,
    ApiKeyAuth,
    FakeAddressPoint,
    FakeEndpoint,
    KnownGeoPoint,
    MemoryCache,
    NominatimPoint,
    OpenAuth,
    WirePayload,
    hessen_cadastre,
)

WIESBADEN = Address("Steubenstraße 24", "65189", "Wiesbaden")

ALKIS_JSON = json.dumps(
    {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "label": "2/9",
                    "areaValue": 465,
                    "nationalCadastralReference": "060589124000020009__",
                },
            }
        ],
    }
).encode("utf-8")

BORIS_XML = (
    b'<?xml version="1.0" encoding="utf-8"?>'
    b'<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"'
    b' xmlns:boris="http://www.adv-online.de/namespaces/adv/brm/2.1">'
    b"<wfs:member><boris:BR_BodenrichtwertZonal>"
    b"<boris:bodenrichtwert>1100.0</boris:bodenrichtwert>"
    b"<boris:stichtag>2024-01-01</boris:stichtag>"
    b"</boris:BR_BodenrichtwertZonal></wfs:member>"
    b"</wfs:FeatureCollection>"
)


def test_hessen_mvp_returns_parcel_and_land_value() -> None:
    endpoint = FakeEndpoint(
        {
            "spatial-objects/710": WirePayload(200, ALKIS_JSON),
            "gds.hessen.de/wfs2/boris": WirePayload(200, BORIS_XML),
        }
    )
    locator = FakeAddressPoint({WIESBADEN.key(): KnownGeoPoint(50.0826134, 8.2511749)})
    cadastre = hessen_cadastre(endpoint, locator, MemoryCache())

    parcel = cadastre.at(WIESBADEN)

    assert parcel.known() is True
    assert parcel.identifier() == "2/9"
    assert parcel.area_sqm() == 465.0
    assert parcel.land_value().known() is True
    assert parcel.land_value().euro_per_sqm() == 1100.0
    assert parcel.land_value().reference_date() == "2024-01-01"
    assert parcel.land_value().worth_for(parcel.area_sqm()) == 511500.0


def test_missing_parcel_returns_unknown_parcel() -> None:
    empty_geojson = json.dumps({"type": "FeatureCollection", "features": []}).encode("utf-8")
    endpoint = FakeEndpoint({"spatial-objects/710": WirePayload(200, empty_geojson)})
    locator = FakeAddressPoint({WIESBADEN.key(): KnownGeoPoint(50.0826134, 8.2511749)})
    cadastre = hessen_cadastre(endpoint, locator, MemoryCache())

    parcel = cadastre.at(WIESBADEN)

    assert parcel.known() is False
    assert parcel.identifier() == ""
    assert parcel.area_sqm() == 0.0
    assert parcel.land_value().known() is False
    assert parcel.land_value().worth_for(465.0) == 0.0


def test_unresolved_address_returns_unknown_parcel() -> None:
    endpoint = FakeEndpoint({})
    locator = FakeAddressPoint({})
    cadastre = hessen_cadastre(endpoint, locator, MemoryCache())

    parcel = cadastre.at(WIESBADEN)

    assert parcel.known() is False


def test_invalid_address_fails_fast() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        Address(" ", "65189", "Wiesbaden").query()


def test_http_error_fails_fast() -> None:
    endpoint = FakeEndpoint({"spatial-objects/710": WirePayload(502, b"Bad Gateway")})
    locator = FakeAddressPoint({WIESBADEN.key(): KnownGeoPoint(50.0826134, 8.2511749)})
    cadastre = hessen_cadastre(endpoint, locator, MemoryCache())

    with pytest.raises(RuntimeError, match="Fake HTTP error"):
        cadastre.at(WIESBADEN)


def test_nominatim_point_resolves_and_handles_empty_results() -> None:
    found = json.dumps([{"lat": "50.0826134", "lon": "8.2511749"}]).encode("utf-8")
    point = NominatimPoint(
        FakeEndpoint({"nominatim.example/search": WirePayload(200, found)}),
        "https://nominatim.example",
    ).locate(WIESBADEN)
    assert point.known() is True
    assert point.latitude() == pytest.approx(50.0826134)
    assert point.longitude() == pytest.approx(8.2511749)

    missing = NominatimPoint(
        FakeEndpoint({"nominatim.example/search": WirePayload(200, b"[]")}),
        "https://nominatim.example",
    ).locate(WIESBADEN)
    assert missing.known() is False


def test_auth_objects_supply_expected_headers_and_params() -> None:
    assert OpenAuth().headers() == {}
    assert OpenAuth().params() == {}
    assert ApiKeyAuth("X-API-Key", "secret").headers() == {"X-API-Key": "secret"}
    assert ApiKeyAuth("X-API-Key", "secret").params() == {}
