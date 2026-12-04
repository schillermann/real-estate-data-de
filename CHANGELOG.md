# Changelog

Alle nennenswerten Änderungen an `real-estate-data-de` werden in dieser Datei dokumentiert.

Das Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.1.0/),
und dieses Projekt folgt [Semantic Versioning](https://semver.org/lang/de/).

## [1.0.0] - 2026-12-04

### Hinzugefügt
- **Persistenter PostgreSQL-Cache (`cadastre/postgres_cache.py`):**
  - `PostgresParcelCache` gegen das `ParcelCache`-Protokoll (PostgreSQL-UPSERT + `schema_sql()` DDL).
  - `SqlDatabase`, `DbConnection`, `DbHandle`, `DbApiDatabase` (driver-unabhängige DB-API-2.0-Anbindung für z. B. `psycopg`/`psycopg2` ohne neue Runtime-Abhängigkeit) und `FakeSqlDatabase`.
  - `SqlTable`-Wertobjekt zur SQL-Identifier-Validierung.
  - `LayeredCache`-Dekorator für mehrstufiges Caching (z. B. `MemoryCache` L1 + `PostgresParcelCache` L2 mit automatischem L1-Backfill).
- **Einheitliche Objekt-Anreicherung (`profile/`):**
  - `PropertyProfile`, `KnownProfile`, `EmptyProfile`, `MappedProfile` und `PortalProfile` für transparente Zusammenfassungen (Flurstück, Fläche, BRW, Bodenwert, Flurkarte, Lizenz-Attribution & 1-Klick-Deep-Link).
  - `PropertyProfiles`, `EnrichedProfiles`, `FallbackProfiles`, `PortalProfiles` und `FakeProfiles` für deklarative Komposition und offline-fähige Integrationstests (0 HTTP-Calls).
- **Release-Dokumentation:** `CHANGELOG.md` sowie finalisiertes `README.md` mit Quickstart, Composition-Root-Beispiel, privater Git-Tag-Installation (Deploy-Key / Access-Token) und Quellen-/Lizenz-Übersicht.

## [0.3.0] - 2026-12-04

### Hinzugefügt
- **Flurkarten (`maps/`):** `ParcelMap`, `PngMap`, `EmptyMap`, `WmsParcelMap`, `WmsSource` sowie Dekoratoren (`FallbackParcelMaps`, `RegionalParcelMaps`, `CachedParcelMaps`, `ActiveParcelMaps`).
- **Weitere Open-Data-Bundesländer (`cadastre/states.py`):** Konfigurationen für NRW, Berlin, Hamburg, Baden-Württemberg, Rheinland-Pfalz, Schleswig-Holstein und Sachsen.
- **Kommerzielle bundesweite Quellen (`cadastre/commercial.py`):** `CommercialCadastre`, `JsonSource`, `JsonPath`, `onmaps_source`, `deukos_source`.
- **Praxis-Sonderfälle & Beobachtbarkeit:** `ParcelGroup`, `CitedCadastre`, `AttributedParcel`, `PortalFallbackParcel`, `RegionalPortalLink`, `TimedCadastre` und `MemoryMetrics`.

## [0.2.0] - 2026-12-04

### Hinzugefügt
- **Erweiterte Authentifizierung (`auth/`):** `ApiKeyAuth`, `QueryKeyAuth`, `BasicAuth`, `BearerAuth`, `TokenAuth` (`AccessToken`/`StaticToken`), `CombinedAuth`.
- **Multi-API-Dekoratoren (`cadastre/`):** `RegionalCadastre` (`PostalPrefix`, `PostalRange`, `UnionRegion`), `ActiveCadastre`, `MergedCadastre` und `MergedParcel`.

## [0.1.0] - 2026-12-04

### Hinzugefügt
- **Hessen-MVP:** `Address`, `GeoPoint`, `UnknownGeoPoint`, `NominatimPoint`, `OgcCadastre` (Hessen ALKIS), `WfsLandValues` (Hessen BORIS), `KnownParcel`/`UnknownParcel`, `KnownLandValue`/`UnknownLandValue`.
- **Basis-Dekoratoren:** `ValuedParcel`, `EnrichedCadastre`, `FallbackCadastre`, `CachedCadastre`, `MemoryCache`.
- **Qualitäts-Leitplanken:** Automatisierte Elegant-Objects-Architekturtests (`tests/architecture/`), `ruff`, `pyright` (strict) und GitHub-Actions-CI.
