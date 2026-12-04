"""Live contract smoke test against Hessen ALKIS, BORIS, and OpenStreetMap Nominatim."""

from __future__ import annotations

import pytest

from real_estate_data_de import (
    Address,
    LiveEndpoint,
    MemoryCache,
    NominatimPoint,
    OpenAuth,
    hessen_cadastre,
)


@pytest.mark.live
def test_hessen_live_steubenstrasse_24_wiesbaden() -> None:
    endpoint = LiveEndpoint(OpenAuth(), 15.0, "real-estate-data-de/0.1")
    locator = NominatimPoint(endpoint, "https://nominatim.openstreetmap.org")
    cadastre = hessen_cadastre(endpoint, locator, MemoryCache())

    parcel = cadastre.at(Address("Steubenstraße 24", "65189", "Wiesbaden"))

    assert parcel.known() is True
    assert parcel.identifier() == "2/9"
    assert parcel.area_sqm() == 465.0
    assert parcel.land_value().known() is True
    assert parcel.land_value().euro_per_sqm() > 0.0
    assert parcel.land_value().reference_date() != ""
