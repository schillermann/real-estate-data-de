"""Unit tests for Yegor's Decorator Pattern composition on Cadastre and Parcel."""

from __future__ import annotations

from real_estate_data_de import (
    Address,
    CachedAddressPoint,
    CachedCadastre,
    EnrichedCadastre,
    FakeAddressPoint,
    FakeCadastre,
    FakeLandValues,
    FallbackCadastre,
    GeoPoint,
    KnownGeoPoint,
    KnownLandValue,
    KnownParcel,
    MemoryCache,
    Parcel,
    UnknownLandValue,
    ValuedParcel,
)

WIESBADEN = Address("Steubenstraße 24", "65189", "Wiesbaden")
FRANKFURT = Address("Zeil 1", "60313", "Frankfurt")


class CountingCadastre:
    """Test-only fake counting how many times the wrapped Cadastre is invoked."""

    def __init__(self, origin: FakeCadastre) -> None:
        self._origin = origin
        self.calls = 0

    def at(self, address: Address) -> Parcel:
        self.calls += 1
        return self._origin.at(address)


def test_valued_parcel_decorates_without_mutating_origin() -> None:
    base = KnownParcel("2/9", 465.0, UnknownLandValue())
    decorated = ValuedParcel(base, KnownLandValue(1100.0, "2024-01-01"))

    assert base.land_value().known() is False
    assert decorated.known() is True
    assert decorated.identifier() == "2/9"
    assert decorated.area_sqm() == 465.0
    assert decorated.land_value().euro_per_sqm() == 1100.0


def test_enriched_cadastre_attaches_land_value_to_known_parcel() -> None:
    cadastre = EnrichedCadastre(
        FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())}),
        FakeLandValues({WIESBADEN.key(): KnownLandValue(1100.0, "2024-01-01")}),
    )

    parcel = cadastre.at(WIESBADEN)
    assert parcel.known() is True
    assert parcel.land_value().known() is True
    assert parcel.land_value().worth_for(parcel.area_sqm()) == 511500.0
    assert cadastre.at(FRANKFURT).known() is False


def test_fallback_cadastre_uses_secondary_only_when_primary_unknown() -> None:
    primary = FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())})
    secondary = FakeCadastre(
        {
            WIESBADEN.key(): KnownParcel("ALT", 999.0, UnknownLandValue()),
            FRANKFURT.key(): KnownParcel("10/4", 320.0, UnknownLandValue()),
        }
    )
    cadastre = FallbackCadastre(primary, secondary)

    assert cadastre.at(WIESBADEN).identifier() == "2/9"
    assert cadastre.at(FRANKFURT).identifier() == "10/4"


def test_cached_cadastre_calls_origin_only_once_for_known_parcel() -> None:
    origin = CountingCadastre(
        FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())})
    )
    cadastre = CachedCadastre(origin, MemoryCache())

    first = cadastre.at(WIESBADEN)
    second = cadastre.at(WIESBADEN)

    assert first.identifier() == "2/9"
    assert second.identifier() == "2/9"
    assert origin.calls == 1


class CountingAddressPoint:
    """Test-only fake counting geocoding calls."""

    def __init__(self, origin: FakeAddressPoint) -> None:
        self._origin = origin
        self.calls = 0

    def locate(self, address: Address) -> GeoPoint:
        self.calls += 1
        return self._origin.locate(address)


def test_cached_address_point_avoids_duplicate_geocoding() -> None:
    origin = CountingAddressPoint(
        FakeAddressPoint({WIESBADEN.key(): KnownGeoPoint(50.0826134, 8.2511749)})
    )
    cached = CachedAddressPoint(origin)

    first = cached.locate(WIESBADEN)
    second = cached.locate(WIESBADEN)

    assert first.known() is True
    assert second.latitude() == first.latitude()
    assert origin.calls == 1
