# Roadmap: `real-estate-data-de`

Zurück zur Übersicht: **[README.md](./README.md)** · Technischer Detailplan: **[plan.md](./plan.md)**

Diese Roadmap beschreibt den schrittweisen Ausbau von `real-estate-data-de` zu einer bundesweiten, einheitlichen Schnittstelle für Grundstücks-, Kataster- und Bewertungsdaten (Open Data & kommerziell) nach den Prinzipien von **Elegant Objects** (Yegor Bugayenko).

---

## Überblick der Phasen

| Phase | Fokus | Ziel-Version | Status |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Repository-Fundament & Architektur-Leitplanken | `v0.0.1` | Abgeschlossen |
| **Phase 1 (MVP)** | Hessen-Durchstich (ALKIS + BORIS) & Dekorator-Kern | `v0.1.0` | Abgeschlossen |
| **Phase 2** | Multi-API-Vereinheitlichung (Auth, Fallback, Region, Cache) | `v0.2.0` | Abgeschlossen |
| **Phase 3** | Flurkarten, weitere Bundesländer & kommerzieller Anbieter | `v0.3.0` | Abgeschlossen |
| **Phase 4** | Produktions-Release & Integration in MaklerChat | `v1.0.0` | Abgeschlossen |

---

## Phase 0: Fundament & Architektur-Qualität (`v0.0.1`)

**Ziel:** Sauberes Python-Package (`src/`-Layout, Python 3.11+, nur `httpx` als Runtime-Abhängigkeit) mit automatisierten Architektur-Checks ab dem ersten Commit.

- [x] `pyproject.toml`, `py.typed`, `ruff`, `pyright` (strict) und `pytest` einrichten
- [x] Automatisierte **Pure-OOP-Architektur-Tests** (`tests/architecture/`):
  - Keine Datei über 200 Zeilen
  - Keine `-er`/`-or`-Klassennamen (`Manager`, `Adapter`, `Provider`, `Parser`, `Helper`, …)
  - Keine `Null*`/`Base*`/`Default*`/`Abstract*`-Klassen
  - Keine `get_*`/`set_*`/`is_*`/`has_*`-Methoden und keine privaten Methoden (`_method`)
  - Maximal 4 Attribute und maximal 4 öffentliche Methoden pro Klasse
  - 100 % code-freie Konstruktoren (`__init__` enthält nur Attributzuweisungen)
  - Keine `unittest.mock`-Nutzung — ausschließlich Fakes
- [x] GitHub Actions CI-Pipeline (`.github/workflows/ci.yml`)

---

## Phase 1 (MVP): Hessen-Durchstich (`v0.1.0`)

**Ziel:** Vollständiger, verifizierter Durchstich für das Praxisbeispiel *Steubenstraße 24, 65189 Wiesbaden* — Adresse rein, amtliche Grundstücksfläche (`m²`), Flurstückskennzeichen (`2/9`) und Bodenrichtwert (`€/m²`) raus.

- [x] Domänenobjekte & Null Objects: `Address`, `GeoPoint`, `UnknownGeoPoint`, `KnownParcel`, `UnknownParcel`, `KnownLandValue`, `UnknownLandValue`
- [x] Protokolle: `Cadastre`, `Parcel`, `LandValue`, `LandValues`, `RequestAuth`, `HttpEndpoint`, `AddressPoint`, `ParcelCache`
- [x] Authentifizierung & HTTP: `OpenAuth`, `LiveEndpoint`, `FakeEndpoint`, `WirePayload`
- [x] Adressauflösung: `NominatimPoint`, `CachedAddressPoint` & `FakeAddressPoint`
- [x] Generische Hessen-Anbindung ohne Bundesland-Sonderklassen:
  - `OgcCadastre` + `OgcSource` für **Hessen ALKIS** (`cp:CadastralParcel`)
  - `WfsLandValues` + `WfsSource` für **Hessen BORIS** (`boris:BR_BodenrichtwertZonal`)
- [x] **Decorator Pattern** für flexible Komposition:
  - `ValuedParcel` (ergänzt ein `Parcel` um seinen `LandValue`)
  - `EnrichedCadastre` (kombiniert Kataster- und Bodenrichtwert-Quelle)
  - `FallbackCadastre` (Rückfall auf sekundäre Quelle bei `UnknownParcel`)
  - `CachedCadastre` + `MemoryCache` (vermeidet doppelte API-Aufrufe)
- [x] Offline-Unit-Tests mit Fakes (`tests/unit/`) und optionaler Live-Contract-Test (`tests/contract/`, `@pytest.mark.live`)

---

## Phase 2: Multi-API-Vereinheitlichung (`v0.2.0`)

**Ziel:** Beliebig viele kostenfreie und kommerzielle APIs deklarativ über Dekoratoren kombinieren — ohne `if/else`-Logik im Aufrufer.

- [x] Erweiterte Auth-Objekte: `ApiKeyAuth`, `QueryKeyAuth`, `BasicAuth`, `BearerAuth`, `TokenAuth` (`AccessToken`/`StaticToken`), `CombinedAuth`
- [x] `RegionalCadastre` + `Region`-Dekoratoren (`PostalPrefix`, `PostalRange`, `UnionRegion`): Automatische Zuordnung nach Bundesland / Postleitzahl
- [x] `ActiveCadastre`: Aktivierung einer Quelle nur bei vorhandenen Zugangsdaten (`RequestAuth.ready()`, sonst sauberer Durchfall auf die nächste Quelle)
- [x] `MergedCadastre` + `MergedParcel`: Flexible Zusammenführung beliebiger Teil-Quellen
- [x] Vollständige isolierte Testabdeckung aller Dekoratoren mit `FakeCadastre`

---

## Phase 3: Produktionsreife, Flurkarten & Erweiterungspunkte (`v0.3.0`)

**Ziel:** Bundesweite Abdeckung (Open Data + kommerzieller Fallback), Flurkarten-Ausschnitte und rechtssichere Quellenangaben.

- [x] **Flurkarten (`maps/`):** `ParcelMap`, `PngMap`, `EmptyMap`, `WmsParcelMap` (OGC WMS `GetMap`) + Dekoratoren (`FallbackParcelMaps`, `RegionalParcelMaps`, `CachedParcelMaps`)
- [x] **Weitere Open-Data-Bundesländer** rein per `OgcSource`/`WfsSource`/`WmsSource`-Konfiguration (NRW, Berlin, Hamburg, Baden-Württemberg, Rheinland-Pfalz, Schleswig-Holstein, Sachsen)
- [x] **Erste kommerzielle bundesweite Quelle** (`CommercialCadastre` + `JsonSource` mit `onmaps_source` / `deukos_source` — schließt u. a. Bayern)
- [x] **Praxis-Sonderfälle:**
  - `ParcelGroup` für mehrere Flurstücke an einer Adresse (z. B. Haus + Garage)
  - Rechtssichere Lizenz-Attribution über `CitedCadastre` & `AttributedParcel` (z. B. *„© HVBG (dl-zero-de/2.0)“*)
  - Portal-Deep-Link über `PortalFallbackParcel` & `RegionalPortalLink` als letzter Ausweg
- [x] **Beobachtbarkeit:** `TimedCadastre`-Dekorator + `MemoryMetrics` für Latenz- & Trefferquoten-Metriken
- [x] **Erweiterungs-Blueprint** für künftige Fachbereiche (`valuation/` für Marktwerte, `rent/` für Mietspiegel) im `README.md`

---

## Phase 4: Release & Integration (`v1.0.0`)

**Ziel:** Versioniertes privates Release und nahtlose Integration in anbindende Anwendungen (z. B. MaklerChat) ohne GIS- oder Anbieter-Details im Zielsystem.

- [x] `CHANGELOG.md` (Keep a Changelog) & Git-Tag `v1.0.0`
- [x] Einbindung über gepinnten Git-Tag + Deploy-Key / Access-Token (dokumentiert in `README.md`)
- [x] Persistenter Cache (`PostgresParcelCache` + `LayeredCache` + `DbApiDatabase`) gegen das `ParcelCache`-Protokoll
- [x] Automatische Objekt-Anreicherung (`PropertyProfile`, `EnrichedProfiles`, `FallbackProfiles`, `PortalProfiles`, `MappedProfile`, `PortalProfile`) & 1-Klick-Deep-Link bei unbekannten Adressen
