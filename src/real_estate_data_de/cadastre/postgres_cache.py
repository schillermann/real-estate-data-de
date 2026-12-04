"""PostgreSQL ParcelCache implementation and LayeredCache decorator."""

from __future__ import annotations

from typing import final

from real_estate_data_de.cadastre.decorators import ParcelCache
from real_estate_data_de.cadastre.land_value import (
    KnownLandValue,
    LandValue,
    UnknownLandValue,
)
from real_estate_data_de.cadastre.parcel import KnownParcel, Parcel, UnknownParcel
from real_estate_data_de.cadastre.sql_database import SqlDatabase, SqlTable


@final
class PostgresParcelCache:
    """Persistent PostgreSQL ParcelCache backed by an injected SqlDatabase."""

    def __init__(self, database: SqlDatabase, table: str = "parcel_cache") -> None:
        self._database = database
        self._table = table

    def remember(self, key: str, parcel: Parcel) -> None:
        """Persist a known parcel via PostgreSQL UPSERT."""
        if not parcel.known():
            return
        table = SqlTable(self._table).safe_name()
        value = parcel.land_value()
        sql = (
            f"INSERT INTO {table} "
            "(cache_key, identifier, area_sqm, euro_per_sqm, reference_date) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (cache_key) DO UPDATE SET "
            "identifier = EXCLUDED.identifier, "
            "area_sqm = EXCLUDED.area_sqm, "
            "euro_per_sqm = EXCLUDED.euro_per_sqm, "
            "reference_date = EXCLUDED.reference_date"
        )
        self._database.write(
            sql,
            (
                key,
                parcel.identifier(),
                parcel.area_sqm(),
                value.euro_per_sqm(),
                value.reference_date(),
            ),
        )

    def recall(self, key: str) -> Parcel:
        """Recall a cached parcel by normalized address key or return UnknownParcel."""
        table = SqlTable(self._table).safe_name()
        sql = (
            f"SELECT identifier, area_sqm, euro_per_sqm, reference_date "
            f"FROM {table} WHERE cache_key = %s"
        )
        found = self._database.row(sql, (key,))
        if len(found) < 4:
            return UnknownParcel()
        identifier = str(found[0])
        area_sqm = float(str(found[1]))
        euro_per_sqm = float(str(found[2]))
        reference_date = str(found[3])
        land_value: LandValue = (
            KnownLandValue(euro_per_sqm, reference_date)
            if euro_per_sqm > 0.0
            else UnknownLandValue()
        )
        return KnownParcel(identifier, area_sqm, land_value)

    def schema_sql(self) -> str:
        """Return PostgreSQL DDL statement to create the backing cache table."""
        table = SqlTable(self._table).safe_name()
        return (
            f"CREATE TABLE IF NOT EXISTS {table} ("
            "cache_key TEXT PRIMARY KEY, "
            "identifier TEXT NOT NULL, "
            "area_sqm DOUBLE PRECISION NOT NULL, "
            "euro_per_sqm DOUBLE PRECISION NOT NULL, "
            "reference_date TEXT NOT NULL, "
            "updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"
            ")"
        )


@final
class LayeredCache:
    """Decorator combining a fast L1 ParcelCache (e.g. MemoryCache) with an L2 Postgres cache."""

    def __init__(self, primary: ParcelCache, secondary: ParcelCache) -> None:
        self._primary = primary
        self._secondary = secondary

    def remember(self, key: str, parcel: Parcel) -> None:
        """Store known parcel in both primary and secondary caches."""
        if not parcel.known():
            return
        self._primary.remember(key, parcel)
        self._secondary.remember(key, parcel)

    def recall(self, key: str) -> Parcel:
        """Recall from primary; on miss check secondary and backfill primary."""
        first = self._primary.recall(key)
        if first.known():
            return first
        second = self._secondary.recall(key)
        if second.known():
            self._primary.remember(key, second)
        return second
