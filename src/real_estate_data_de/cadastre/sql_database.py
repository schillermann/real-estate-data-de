"""Minimal SQL database protocols, DB-API 2.0 wrapper, SqlTable, and colocated Fake."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, final


class SqlDatabase(Protocol):
    """Minimal SQL execution contract without coupling to a specific DB driver."""

    def row(self, sql: str, params: Sequence[object]) -> Sequence[object]: ...

    def write(self, sql: str, params: Sequence[object]) -> None: ...


class DbHandle(Protocol):
    """Minimal DB-API 2.0 cursor contract (compatible with psycopg, psycopg2, sqlite3)."""

    def execute(self, sql: str, params: Sequence[object]) -> object: ...

    def fetchone(self) -> Sequence[object] | None: ...

    def close(self) -> None: ...


class DbConnection(Protocol):
    """Minimal DB-API 2.0 connection contract."""

    def cursor(self) -> DbHandle: ...

    def commit(self) -> None: ...


@final
class SqlTable:
    """Validated SQL table identifier protecting against SQL injection."""

    def __init__(self, name: str) -> None:
        self._name = name

    def safe_name(self) -> str:
        """Return validated ASCII SQL identifier or fail fast."""
        if (
            not self._name
            or self._name[0].isdigit()
            or not self._name.replace("_", "").isascii()
            or not self._name.replace("_", "").isalnum()
        ):
            raise ValueError(f"Invalid SQL table name: {self._name!r}")
        return self._name


@final
class DbApiDatabase:
    """Thin SqlDatabase wrapper around any DB-API 2.0 connection (e.g. psycopg)."""

    def __init__(self, connection: DbConnection) -> None:
        self._connection = connection

    def row(self, sql: str, params: Sequence[object]) -> Sequence[object]:
        """Execute a read query and return the first row or an empty tuple."""
        handle = self._connection.cursor()
        try:
            handle.execute(sql, params)
            fetched = handle.fetchone()
        finally:
            handle.close()
        return () if fetched is None else fetched

    def write(self, sql: str, params: Sequence[object]) -> None:
        """Execute a write query and commit the transaction."""
        handle = self._connection.cursor()
        try:
            handle.execute(sql, params)
        finally:
            handle.close()
        self._connection.commit()


@final
class FakeSqlDatabase:
    """In-memory SqlDatabase fake for deterministic offline PostgresParcelCache tests."""

    def __init__(self) -> None:
        self._rows: dict[str, tuple[object, ...]] = {}
        self._queries: list[str] = []

    def row(self, sql: str, params: Sequence[object]) -> Sequence[object]:
        """Record SQL query and return stored row for the primary key or empty tuple."""
        self._queries.append(sql)
        if not params:
            return ()
        return self._rows.get(str(params[0]), ())

    def write(self, sql: str, params: Sequence[object]) -> None:
        """Record SQL query and upsert row keyed by the first parameter."""
        self._queries.append(sql)
        if len(params) < 2:
            return
        self._rows[str(params[0])] = tuple(params[1:])

    def queries(self) -> tuple[str, ...]:
        """Return executed SQL statements in call order."""
        return tuple(self._queries)
