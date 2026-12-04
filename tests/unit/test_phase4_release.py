"""Offline unit tests for Phase 4: PostgresParcelCache, LayeredCache, and PropertyProfiles."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from real_estate_data_de import (
    Address,
    AttributedParcel,
    CachedCadastre,
    CitedCadastre,
    DbApiDatabase,
    EmptyMap,
    EmptyProfile,
    EnrichedProfiles,
    FakeCadastre,
    FakeParcelMaps,
    FakeProfiles,
    FakeSqlDatabase,
    FallbackProfiles,
    KnownLandValue,
    KnownParcel,
    KnownProfile,
    LayeredCache,
    MappedProfile,
    MemoryCache,
    Parcel,
    PngMap,
    PortalProfile,
    PortalProfiles,
    PostgresParcelCache,
    RegionalPortalLink,
    TemplatePortalLink,
    UnknownLandValue,
    UnknownParcel,
    hessen_portal,
    hessen_region,
)

WIESBADEN = Address("Steubenstraße 24", "65189", "Wiesbaden")
MUNICH = Address("Marienplatz 1", "80331", "München")
SAMPLE_PNG = b"\x89PNG\r\n\x1a\nfake-flurkarte"


class CountingCadastre:
    """Fake Cadastre counting calls to verify cache hits."""

    def __init__(self, parcel: Parcel) -> None:
        self._parcel = parcel
        self.calls = 0

    def at(self, address: Address) -> Parcel:
        self.calls += 1
        return self._parcel


class CountingMaps:
    """Fake ParcelMaps counting calls to verify unknown parcels skip map rendering."""

    def __init__(self, png: bytes) -> None:
        self._png = png
        self.calls = 0

    def at(self, address: Address) -> PngMap:
        self.calls += 1
        return PngMap(self._png)


class FakeDbHandle:
    """Fake DB-API 2.0 cursor handle for offline tests."""

    def __init__(self, fetched: Sequence[object] | None) -> None:
        self._fetched = fetched
        self.executed: list[tuple[str, Sequence[object]]] = []
        self.closed = False

    def execute(self, sql: str, params: Sequence[object]) -> object:
        self.executed.append((sql, params))
        return None

    def fetchone(self) -> Sequence[object] | None:
        return self._fetched

    def close(self) -> None:
        self.closed = True


class FakeDbConnection:
    """Fake DB-API 2.0 connection for offline tests."""

    def __init__(self, handle: FakeDbHandle) -> None:
        self._handle = handle
        self.commits = 0

    def cursor(self) -> FakeDbHandle:
        return self._handle

    def commit(self) -> None:
        self.commits += 1


def test_postgres_parcel_cache_roundtrip_and_upsert() -> None:
    db = FakeSqlDatabase()
    cache = PostgresParcelCache(db, table="maklerchat_parcels")

    assert not cache.recall(WIESBADEN.key()).known()

    parcel = KnownParcel("2/9", 465.0, KnownLandValue(1100.0, "2024-01-01"))
    cache.remember(WIESBADEN.key(), parcel)
    recalled = cache.recall(WIESBADEN.key())

    assert recalled.known()
    assert recalled.identifier() == "2/9"
    assert recalled.area_sqm() == 465.0
    assert recalled.land_value().known()
    assert recalled.land_value().euro_per_sqm() == 1100.0
    assert recalled.land_value().reference_date() == "2024-01-01"
    assert recalled.land_value().worth_for(recalled.area_sqm()) == 511500.0
    assert "ON CONFLICT (cache_key) DO UPDATE" in db.queries()[1]
    assert "CREATE TABLE IF NOT EXISTS maklerchat_parcels" in cache.schema_sql()


def test_postgres_parcel_cache_handles_unknown_land_value_and_unknown_parcel() -> None:
    db = FakeSqlDatabase()
    cache = PostgresParcelCache(db)

    cache.remember(WIESBADEN.key(), UnknownParcel())
    assert db.queries() == ()

    cache.remember(WIESBADEN.key(), KnownParcel("12/3", 310.0, UnknownLandValue()))
    recalled = cache.recall(WIESBADEN.key())

    assert recalled.known()
    assert recalled.identifier() == "12/3"
    assert not recalled.land_value().known()


def test_postgres_parcel_cache_rejects_invalid_table_name() -> None:
    for bad_name in ("parcels; DROP TABLE users;", "123_parcels", ""):
        cache = PostgresParcelCache(FakeSqlDatabase(), table=bad_name)
        with pytest.raises(ValueError, match="Invalid SQL table name"):
            cache.recall(WIESBADEN.key())
        with pytest.raises(ValueError, match="Invalid SQL table name"):
            cache.schema_sql()


def test_db_api_database_bridges_dbapi_connection() -> None:
    read_handle = FakeDbHandle(("2/9", 465.0, 1100.0, "2024-01-01"))
    read_conn = FakeDbConnection(read_handle)
    db_read = DbApiDatabase(read_conn)

    assert db_read.row("SELECT 1", ("k",)) == ("2/9", 465.0, 1100.0, "2024-01-01")
    assert read_handle.closed

    empty_handle = FakeDbHandle(None)
    db_empty = DbApiDatabase(FakeDbConnection(empty_handle))
    assert db_empty.row("SELECT 1", ("k",)) == ()
    assert empty_handle.closed

    write_handle = FakeDbHandle(None)
    write_conn = FakeDbConnection(write_handle)
    DbApiDatabase(write_conn).write("INSERT INTO t VALUES (%s)", ("v",))
    assert write_handle.closed
    assert write_conn.commits == 1


def test_layered_cache_backfills_memory_from_postgres() -> None:
    db = FakeSqlDatabase()
    l2 = PostgresParcelCache(db)
    l2.remember(WIESBADEN.key(), KnownParcel("2/9", 465.0, KnownLandValue(1100.0, "2024-01-01")))
    queries_after_seed = len(db.queries())

    l1 = MemoryCache()
    layered = LayeredCache(l1, l2)
    origin = CountingCadastre(KnownParcel("99/9", 100.0, UnknownLandValue()))
    cadastre = CachedCadastre(origin, layered)

    first = cadastre.at(WIESBADEN)
    second = cadastre.at(WIESBADEN)

    assert first.identifier() == "2/9"
    assert second.identifier() == "2/9"
    assert origin.calls == 0
    assert len(db.queries()) == queries_after_seed + 1


def test_enriched_profiles_combines_parcel_valuation_attribution_and_map() -> None:
    parcel = KnownParcel("2/9", 465.0, KnownLandValue(1100.0, "2024-01-01"))
    cited_source = CitedCadastre(
        FakeCadastre({WIESBADEN.key(): parcel}),
        "© HVBG (dl-zero-de/2.0)",
        hessen_portal(),
    )
    maps = FakeParcelMaps({WIESBADEN.key(): PngMap(SAMPLE_PNG)})
    profiles = EnrichedProfiles(cited_source, maps)

    profile = profiles.at(WIESBADEN)

    assert profile.known()
    assert profile.cited_parcel().parcel().identifier() == "2/9"
    assert profile.cited_parcel().attribution() == "© HVBG (dl-zero-de/2.0)"
    assert profile.parcel_map().present()
    assert profile.parcel_map().png_bytes() == SAMPLE_PNG
    summary = profile.summary()
    assert "Flurstück 2/9" in summary
    assert "465 m²" in summary
    assert "BRW 1100 €/m²" in summary
    assert "Bodenwert 511500 €" in summary
    assert "Flurkarte verfügbar" in summary
    assert "© HVBG (dl-zero-de/2.0)" in summary


def test_enriched_profiles_skips_map_and_returns_portal_link_when_unknown() -> None:
    cited_source = CitedCadastre(
        FakeCadastre({}),
        "© HVBG (dl-zero-de/2.0)",
        hessen_portal(),
    )
    maps = CountingMaps(SAMPLE_PNG)
    profile = EnrichedProfiles(cited_source, maps).at(WIESBADEN)

    assert not profile.known()
    assert maps.calls == 0
    assert not profile.parcel_map().present()
    assert "geoportal.hessen.de" in profile.cited_parcel().portal_url()
    assert "Landesportal:" in profile.summary()


def test_mapped_portal_fallback_and_fake_profile_decorators() -> None:
    base_parcel = KnownParcel("2/9", 465.0, KnownLandValue(1100.0, "2024-01-01"))
    base_profile = KnownProfile(AttributedParcel(base_parcel, "© HVBG"), EmptyMap())
    mapped = MappedProfile(base_profile, PngMap(SAMPLE_PNG))

    assert mapped.parcel_map().present()
    assert "Flurkarte verfügbar" in mapped.summary()

    portal_decorated = PortalProfile(EmptyProfile(), "https://portal.example/?q=munich")
    assert not portal_decorated.known()
    assert portal_decorated.cited_parcel().portal_url() == "https://portal.example/?q=munich"
    assert "https://portal.example/?q=munich" in portal_decorated.summary()

    regional_portal = RegionalPortalLink(
        [
            (hessen_region(), hessen_portal()),
            (
                hessen_region(),
                TemplatePortalLink("https://unused.example/?q={query}"),
            ),
        ]
    )
    primary = PortalProfiles(FakeProfiles({}), regional_portal)
    secondary = FakeProfiles({WIESBADEN.key(): mapped})

    resolved = FallbackProfiles(primary, secondary).at(WIESBADEN)
    assert resolved.known()
    assert resolved.parcel_map().present()

    fallback_unknown = FallbackProfiles(primary, FakeProfiles({})).at(WIESBADEN)
    assert not fallback_unknown.known()
    assert "geoportal.hessen.de" in fallback_unknown.cited_parcel().portal_url()

    assert not FakeProfiles({}).at(MUNICH).known()


def test_known_profile_summary_avoids_scientific_notation_for_large_land_values() -> None:
    parcel = KnownParcel("1/1", 1000.0, KnownLandValue(1250.0, "2024-01-01"))
    profile = KnownProfile(AttributedParcel(parcel, "© LDBV"), EmptyMap())

    summary = profile.summary()
    assert "Bodenwert 1250000 €" in summary
    assert "e+" not in summary

