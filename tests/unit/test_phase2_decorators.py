"""Unit tests for Phase 2 multi-API decorators using Fakes (zero mocks)."""

from __future__ import annotations

import pytest

from real_estate_data_de import (
    ActiveCadastre,
    Address,
    ApiKeyAuth,
    CachedCadastre,
    Cadastre,
    FakeCadastre,
    FallbackCadastre,
    KnownLandValue,
    KnownParcel,
    MemoryCache,
    MergedCadastre,
    MergedParcel,
    OpenAuth,
    Parcel,
    PostalPrefix,
    PostalRange,
    RegionalCadastre,
    UnionRegion,
    UnknownLandValue,
    UnknownParcel,
)

WIESBADEN = Address("Steubenstraße 24", "65189", "Wiesbaden")
DUESSELDORF = Address("Königsallee 1", "40212", "Düsseldorf")
MUENCHEN = Address("Marienplatz 1", "80331", "München")
DIEZ_BORDER = Address("Wilhelmstraße 1", "65582", "Diez")


class CountingCadastre:
    """Test-only fake counting how many times the wrapped Cadastre is invoked."""

    def __init__(self, origin: Cadastre) -> None:
        self._origin = origin
        self.calls = 0

    def at(self, address: Address) -> Parcel:
        self.calls += 1
        return self._origin.at(address)


def test_postal_prefix_range_and_union_region() -> None:
    hessen_south = PostalPrefix(("60", "65"))
    hessen_north = PostalRange(34000, 36999)
    hessen = UnionRegion(hessen_south, hessen_north)

    assert hessen.matches(WIESBADEN) is True
    assert hessen.matches(Address("Königsplatz 1", "34117", "Kassel")) is True
    assert hessen.matches(DUESSELDORF) is False
    assert PostalPrefix((" 65 ", "")).matches(WIESBADEN) is True
    assert PostalPrefix(("   ",)).matches(WIESBADEN) is False
    assert PostalRange(34000, 36999).matches(Address("Test 1", "abcde", "Ort")) is False

    with pytest.raises(ValueError, match="start <= end"):
        PostalRange(65999, 65000).matches(WIESBADEN)


def test_regional_cadastre_routes_by_region_and_handles_border_overlap() -> None:
    hessen = CountingCadastre(
        FakeCadastre({WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue())})
    )
    rlp = CountingCadastre(
        FakeCadastre({DIEZ_BORDER.key(): KnownParcel("7/1", 520.0, UnknownLandValue())})
    )
    nrw = CountingCadastre(
        FakeCadastre({DUESSELDORF.key(): KnownParcel("12/3", 310.0, UnknownLandValue())})
    )
    regional = RegionalCadastre(
        (
            (PostalPrefix(("65",)), hessen),
            (PostalPrefix(("65",)), rlp),
            (PostalPrefix(("40",)), nrw),
        )
    )

    assert regional.at(WIESBADEN).identifier() == "2/9"
    assert hessen.calls == 1
    assert rlp.calls == 0
    assert nrw.calls == 0

    assert regional.at(DIEZ_BORDER).identifier() == "7/1"
    assert hessen.calls == 2
    assert rlp.calls == 1

    assert regional.at(DUESSELDORF).identifier() == "12/3"
    assert nrw.calls == 1

    assert regional.at(MUENCHEN).known() is False


def test_active_cadastre_skips_origin_when_auth_is_not_ready() -> None:
    origin = CountingCadastre(
        FakeCadastre({MUENCHEN.key(): KnownParcel("99/1", 600.0, UnknownLandValue())})
    )

    inactive = ActiveCadastre(origin, ApiKeyAuth("X-API-Key", ""))
    assert inactive.at(MUENCHEN).known() is False
    assert origin.calls == 0

    active = ActiveCadastre(origin, ApiKeyAuth("X-API-Key", "live-secret"))
    assert active.at(MUENCHEN).identifier() == "99/1"
    assert origin.calls == 1

    open_active = ActiveCadastre(origin, OpenAuth())
    assert open_active.at(MUENCHEN).known() is True
    assert origin.calls == 2


def test_merged_parcel_fills_only_missing_fields_from_secondary() -> None:
    alkis = KnownParcel("2/9", 465.0, UnknownLandValue())
    boris = KnownParcel("IGNORED", 999.0, KnownLandValue(1100.0, "2024-01-01"))
    merged = MergedParcel(alkis, boris)

    assert merged.known() is True
    assert merged.identifier() == "2/9"
    assert merged.area_sqm() == 465.0
    assert merged.land_value().euro_per_sqm() == 1100.0
    assert merged.land_value().worth_for(merged.area_sqm()) == 511500.0

    unknown_merged = MergedParcel(UnknownParcel(), UnknownParcel())
    assert unknown_merged.known() is False

    blank_id_merged = MergedParcel(
        KnownParcel("   ", 465.0, UnknownLandValue()),
        KnownParcel("2/9", 0.0, KnownLandValue(1100.0, "2024-01-01")),
    )
    assert blank_id_merged.identifier() == "2/9"
    assert blank_id_merged.area_sqm() == 465.0
    assert blank_id_merged.land_value().euro_per_sqm() == 1100.0


def test_merged_cadastre_combines_partial_sources_and_short_circuits() -> None:
    complete_source = CountingCadastre(
        FakeCadastre(
            {
                DUESSELDORF.key(): KnownParcel(
                    "12/3", 310.0, KnownLandValue(900.0, "2024-01-01")
                ),
                WIESBADEN.key(): KnownParcel("2/9", 465.0, UnknownLandValue()),
            }
        )
    )
    boris_only = CountingCadastre(
        FakeCadastre(
            {
                WIESBADEN.key(): KnownParcel("", 0.0, KnownLandValue(1100.0, "2024-01-01")),
            }
        )
    )
    cadastre = MergedCadastre((complete_source, boris_only))

    duesseldorf = cadastre.at(DUESSELDORF)
    assert duesseldorf.identifier() == "12/3"
    assert duesseldorf.land_value().euro_per_sqm() == 900.0
    assert complete_source.calls == 1
    assert boris_only.calls == 0

    wiesbaden = cadastre.at(WIESBADEN)
    assert wiesbaden.identifier() == "2/9"
    assert wiesbaden.area_sqm() == 465.0
    assert wiesbaden.land_value().euro_per_sqm() == 1100.0
    assert boris_only.calls == 1

    assert cadastre.at(MUENCHEN).known() is False
    assert isinstance(cadastre.at(MUENCHEN), UnknownParcel)
    assert MergedCadastre(()).at(WIESBADEN).known() is False


def test_multi_api_composition_root_combines_cache_fallback_region_and_active() -> None:
    hessen = CountingCadastre(
        FakeCadastre(
            {WIESBADEN.key(): KnownParcel("2/9", 465.0, KnownLandValue(1100.0, "2024-01-01"))}
        )
    )
    commercial = CountingCadastre(
        FakeCadastre(
            {MUENCHEN.key(): KnownParcel("88/4", 540.0, KnownLandValue(2500.0, "2024-01-01"))}
        )
    )
    auth = ApiKeyAuth("X-API-Key", "commercial-secret")
    cadastre = CachedCadastre(
        FallbackCadastre(
            RegionalCadastre(((PostalPrefix(("65",)), hessen),)),
            ActiveCadastre(commercial, auth),
        ),
        MemoryCache(),
    )

    assert cadastre.at(WIESBADEN).identifier() == "2/9"
    assert cadastre.at(WIESBADEN).identifier() == "2/9"
    assert hessen.calls == 1
    assert commercial.calls == 0

    assert cadastre.at(MUENCHEN).identifier() == "88/4"
    assert cadastre.at(MUENCHEN).identifier() == "88/4"
    assert commercial.calls == 1
