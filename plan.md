# Schritt-für-Schritt-Plan: `real-estate-data-de` (Pure OOP / Elegant Objects)

Ein eigenständiges, **privates Python-Repository (`real-estate-data-de`)**, das heterogene externe Immobilien-, Kataster-, Bodenrichtwert-, Karten- und künftige Bewertungs-/Mietspiegel-APIs (Open Data & kommerziell) hinter **einheitlichen, erweiterbaren Domänen-Verträgen** vereinheitlicht — konsequent nach **Yegor Bugayenkos Elegant Objects** entworfen.

> [!IMPORTANT]
> **Leitprinzip (Elegant Objects):** Keine Manager, Provider, Adapter, Parser, Helper oder DTOs. Jede Klasse repräsentiert ein lebendiges Domänenobjekt oder einen unveränderlichen Dekorator (`Parcel`, `LandValue`, `OgcCadastre`, `FallbackCadastre`, `CachedCadastre`, `UnknownParcel`).
>
> **Erweiterbarkeit ohne Umbau:** Jeder Fachbereich (`cadastre/`, `valuation/`, `rent/`, `maps/`) ist ein eigenes Feature-Package mit eigenem Protokoll — neue Datenarten (z. B. Marktwert, Mietspiegel, Energie/Umfeld) docken später als neue Feature-Packages an, ohne bestehende Verträge zu brechen.

---

## Festgelegte Eckpunkte

| Entscheidung | Festlegung |
| :--- | :--- |
| **Repository & Package** | `real-estate-data-de` (`import real_estate_data_de`) |
| **Erweiterbarkeit** | Modular nach Fachbereichen (`cadastre/`, `maps/`, später `valuation/`, `rent/`, …) |
| **MVP-Start** | Beispiel vom Makler in Hessen (*Steubenstraße 24, Wiesbaden* — ALKIS + BORIS) |
| **Verteilung** | Privates Git-Repository (Einbindung via Git-Tag, z. B. `git+ssh://...@v0.1.0`) |

---

## Architektur-Überblick (Zielbild)

```mermaid
flowchart LR
    App["MaklerChat (Aufrufer)"] --> Cache["CachedCadastre"]
    Cache --> Fallback["FallbackCadastre"]
    Fallback --> Region["RegionalCadastre (PLZ / Bundesland)"]
    Region --> Hessen["OgcCadastre (Hessen Open Data)"]
    Region --> NRW["OgcCadastre (NRW Open Data)"]
    Fallback --> Commercial["CommercialCadastre (Bundesweit, API-Key)"]
    Hessen --> AuthOpen["OpenAuth"]
    Commercial --> AuthKey["ApiKeyAuth"]
```

---

## Phase 0: Repository-Fundament & Elegant-Objects-Leitplanken

**Ziel:** Sauberes, privates Python-Repo mit automatisierter Durchsetzung der OOP-Regeln ab Commit 1.

### Verzeichnisstruktur (Package-by-Feature, offen für Erweiterungen)

```text
real-estate-data-de/
├── pyproject.toml
├── README.md
├── CHANGELOG.md
├── .github/workflows/ci.yml
├── src/real_estate_data_de/
│   ├── py.typed
│   ├── address/          # Address, GeoPoint, UnknownGeoPoint, AddressPoint
│   ├── auth/             # RequestAuth, OpenAuth, ApiKeyAuth, BasicAuth, BearerAuth
│   ├── http/             # HttpEndpoint, LiveEndpoint, FakeEndpoint, WirePayload
│   ├── cadastre/         # Cadastre, Parcel, KnownParcel, UnknownParcel,
│   │                     # LandValue, KnownLandValue, UnknownLandValue,
│   │                     # OgcSource, OgcCadastre, RegionalCadastre, FallbackCadastre,
│   │                     # MergedCadastre, CachedCadastre, ActiveCadastre, FakeCadastre
│   ├── maps/             # ParcelMap, PngMap, EmptyMap, WmsParcelMap
│   └── (später)          # valuation/ (Marktwert), rent/ (Mietspiegel), ...
└── tests/
    ├── architecture/     # Automatische Pure-OOP-Vertragsprüfung (AST-Checks)
    ├── unit/             # Reine Offline-Tests mit Fakes (0 Mocks!)
    └── contract/         # Optionale Live-Smoke-Tests (@pytest.mark.live)
```

### Checklist Phase 0
- [ ] Privates Git-Repository `real-estate-data-de` mit `src/`-Layout und `pyproject.toml` (Python 3.11+, `httpx` als einzige Runtime-Abhängigkeit, keine schweren C-GIS-Abhängigkeiten wie GDAL) anlegen.
- [ ] `py.typed`-Marker für vollständige Typ-Unterstützung (`pyright` strict) hinzufügen.
- [ ] Tooling konfigurieren: `pyright`, `ruff`, `pytest`.
- [ ] **Architektur-Tests (`tests/architecture/`)** schreiben, die automatisch bei jedem Commit prüfen:
  - [ ] Keine Datei über 200 Zeilen
  - [ ] Keine `-er` / `-or`-Klassennamen (`Adapter`, `Client`, `Provider`, `Handler`, `Manager`, `Parser`, `Resolver`, `Helper`)
  - [ ] Keine `Null*`, `Base*`, `Default*`, `Abstract*`-Klassennamen
  - [ ] Keine `get_*` / `set_*` / `is_*` / `has_*`-Methoden
  - [ ] Keine privaten Methoden (`_method`) im Produktivcode
  - [ ] Maximal 4 Attribute und maximal 4 öffentliche Methoden pro Klasse
  - [ ] 100 % code-freie Konstruktoren (nur Attributzuweisungen in `__init__`)
  - [ ] Kein `unittest.mock` im gesamten Repository
- [ ] GitHub Actions CI-Pipeline (`.github/workflows/ci.yml`) für `pyright`, `ruff`, `pytest tests/unit tests/architecture` einrichten.

**Definition of Done:** Leeres Package baut sauber, `pip install -e .` funktioniert, Architektur-Wächter sind grün.

---

## Phase 1: Minimum Viable Product (MVP) — Makler-Beispiel in Hessen

**Ziel:** Ein vollständiger, verifizierter Durchstich für das Beispiel vom Makler (*Steubenstraße 24, Wiesbaden*): *Adresse rein → amtliche Grundstücksfläche (`m²`), Flurstückskennzeichen (`2/9`) und Bodenrichtwert (`€/m²`) raus* — komplett mit Fakes getestet.

### Kernverträge (Protocols & Null Objects)

- **`Cadastre` (`Protocol`):**
  - `at(address: Address) -> Parcel`
- **`Parcel` (`Protocol`):**
  - `known() -> bool`
  - `identifier() -> str` (z. B. Gemarkung / Flur / Flurstück `2/9`)
  - `area_sqm() -> float` (amtliche Fläche in m²)
  - `land_value() -> LandValue` (Bodenrichtwert + Stichtag)
- **`LandValue` (`Protocol`):**
  - `known() -> bool`
  - `euro_per_sqm() -> float`
  - `reference_date() -> str`
  - `worth_for(area_sqm: float) -> float` (Verhalten statt passivem DTO!)
- **Null Objects:** `UnknownParcel`, `UnknownLandValue`, `UnknownGeoPoint` (geben nie `None` zurück).

### Checklist Phase 1 (MVP)
- [ ] Domänenobjekte `Address`, `GeoPoint`, `UnknownGeoPoint` implementieren.
- [ ] `Parcel`-Protokoll, `KnownParcel` und `UnknownParcel` implementieren.
- [ ] `LandValue`-Protokoll, `KnownLandValue` und `UnknownLandValue` implementieren (inkl. `worth_for(area_sqm)`).
- [ ] `RequestAuth`-Protokoll + `OpenAuth` implementieren.
- [ ] `HttpEndpoint`-Protokoll + `LiveEndpoint` (dünne `httpx`-Kapselung mit Timeout) + `FakeEndpoint` implementieren.
- [ ] Hausnummernscharfe Adressauflösung (`AddressPoint`) + `FakeAddressPoint` umsetzen.
- [ ] Generisches `OgcCadastre` (OGC API Features / WFS Punkt-in-Polygon-Abfrage) + Konfigurationsobjekt `OgcSource` (Endpoint, Layer, Feldmapping) bauen.
- [ ] Hessen-Konfiguration (`hessen_alkis`, `hessen_boris`) als reine `OgcSource`-Instanzen anlegen — **keine** Hessen-Sonderklasse.
- [ ] `FakeCadastre` direkt in `src/real_estate_data_de/cadastre/` kolokalisieren.
- [ ] Unit-Tests mit `FakeEndpoint` für Erfolgsfall, fehlendes Flurstück (`UnknownParcel`), ungültige Adresse und API-Fehler (Fail-Fast) schreiben.
- [ ] Live-Contract-Test (`@pytest.mark.live`) mit *„Steubenstraße 24, 65189 Wiesbaden“* erfolgreich ausführen.
- [ ] Tag `v0.1.0` im privaten Git-Repo erstellen.

**Definition of Done (MVP):** `cadastre.at(Address("Steubenstraße 24", "65189", "Wiesbaden"))` liefert verifiziert `Flurstück 2/9`, amtliche Fläche in `m²` und Bodenrichtwert in `€/m²`.

---

## Phase 2: Multi-API-Vereinheitlichung (Auth, Komposition, Fallback & Cache)

**Ziel:** Beliebig viele heterogene APIs (kostenlos & kostenpflichtig, unterschiedliche Auth-Verfahren) deklarativ zusammenstecken — ohne `if/else`-Spaghetti.

### Kompositions-Bausteine (Dekoratoren)

- **Authentifizierung (`auth/`):**
  - `OpenAuth` (keine Credentials)
  - `ApiKeyAuth` (Header oder Query-Parameter)
  - `BasicAuth` (Benutzername + Passwort)
  - `BearerAuth` (statischer Token oder OAuth2-Token-Objekt)
- **Komposition (`cadastre/`):**
  - `RegionalCadastre`: Wählt anhand Bundesland/PLZ die passende `Cadastre`-Instanz (bei unbekannter Region → `UnknownParcel`).
  - `FallbackCadastre`: Fragt primäre Quelle; nur wenn `not parcel.known()`, wird die sekundäre Quelle gefragt.
  - `MergedCadastre`: Kombiniert mehrere Teil-Quellen (z. B. Fläche & Flurstück aus ALKIS + Bodenrichtwert aus BORIS) zu einem vollständigen `Parcel`.
  - `CachedCadastre`: Speichert Ergebnisse (In-Memory oder injizierter `ParcelCache` für Postgres/Redis) — schützt vor unnötigen Pay-per-Call-Kosten.
  - `ActiveCadastre`: Aktiviert eine Quelle nur bei vorhandenen Credentials (sonst sofort `UnknownParcel` → sauberer Durchfall in der Fallback-Kette).

### Checklist Phase 2
- [ ] `ApiKeyAuth`, `BasicAuth` und `BearerAuth` implementieren und per Konstruktor in `LiveEndpoint` injizieren.
- [ ] `FallbackCadastre` (beliebig verkettbar) implementieren.
- [ ] `MergedCadastre` implementieren, sodass Flurstück-API und Bodenrichtwert-API unabhängig austauschbar sind.
- [ ] `RegionalCadastre` (Zuordnung PLZ/Bundesland → Quelle) implementieren.
- [ ] `CachedCadastre` + `MemoryCache` + `ParcelCache`-Protokoll implementieren.
- [ ] `ActiveCadastre` (Credential-Prüfung ohne Absturz bei fehlendem API-Key) implementieren.
- [ ] Alle Dekoratoren isoliert mit `FakeCadastre` testen (inkl. Nachweis, dass `CachedCadastre` die nachgelagerte API nur 1× aufruft).
- [ ] Tag `v0.2.0` im privaten Git-Repo erstellen.

**Definition of Done:** Eine Beispiel-Komposition verbindet `CachedCadastre(FallbackCadastre(RegionalCadastre(...), CommercialCadastre(...)))` in unter 15 Zeilen Code im Composition Root.

---

## Phase 3: Produktionsreife, Flurkarte & Erweiterungspunkte

**Ziel:** Flurkarten-Bilder, weitere Bundesländer, erste kommerzielle bundesweite Quelle, Sonderfälle und offene Struktur für künftige Bewertungs-Packages.

### Checklist Phase 3
- [ ] **Flurkarten-Ausschnitt (`maps/`):**
  - [ ] `ParcelMap`-Protokoll (`present()`, `png_bytes()`, `mime_type()`), `PngMap` und `EmptyMap` implementieren.
  - [ ] `WmsParcelMap` (OGC WMS `GetMap` zentriert auf die Flurstücks-Bounding-Box, optional mit Bodenrichtwert-Layer) umsetzen.
- [ ] **Weitere Open-Data-Bundesländer** rein über `OgcSource`-Konfiguration ergänzen (z. B. NRW, Berlin, Hamburg, Baden-Württemberg, Rheinland-Pfalz, Schleswig-Holstein, Sachsen).
- [ ] **Erste kommerzielle bundesweite Quelle** hinter demselben `Cadastre`-Protokoll anbinden (z. B. DEUKOS / onmaps oder Sprengnetter — schließt u. a. Bayern lückenlos).
- [ ] **Reale Sonderfälle abbilden:**
  - [ ] **Mehrere Flurstücke an einer Adresse:** `ParcelGroup` (z. B. Haupthaus + separates Garagenflurstück).
  - [ ] **Quellenangabe / Lizenz-Attribution:** Jedes `Parcel` kennt seine Herkunft (`attribution()`, z. B. *„© HVBG (dl-zero-de/2.0)“*) für rechtssichere Nutzung in Exposés & Einwertungen.
  - [ ] **Portal-Deep-Link als letzter Fallback:** `UnknownParcel` liefert optional den direkten Suchlink zum zuständigen Landesportal.
- [ ] **Beobachtbarkeit:** Dekorator `TimedCadastre` für Latenz- & Trefferquoten-Metriken ohne Logging-Ballast in den Kernklassen.
- [ ] **Erweiterungs-Blueprint dokumentieren:** Kurzer Leitfaden im `README.md`, wie neue Domänen-Packages (z. B. `valuation/` für Marktwerte oder `rent/` für Mietspiegel) nach demselben Muster (`Protocol` + `Unknown*` + `Fake*` + Dekoratoren) ergänzt werden.

**Definition of Done:** Bundesweite Abdeckung (Open Data + kommerzieller Fallback), Flurkarten-PNGs funktionieren, Attribution ist rechtssicher am Ergebnisobjekt, Architektur ist offen für `valuation/` & `rent/`.

---

## Phase 4: Release & Integration in MaklerChat

**Ziel:** Versioniertes, dokumentiertes privates Package (`v1.0.0`) mit sauberer Integration in MaklerChat — ohne jegliche GIS- oder Fremd-API-Details im MaklerChat-Code.

### Checklist Phase 4
- [ ] **Packaging & privates Release:**
  - [ ] `README.md` mit Quickstart, Composition-Root-Beispiel und Quellen-/Lizenz-Übersicht finalisieren.
  - [ ] `CHANGELOG.md` (Keep a Changelog) pflegen und `v1.0.0` als Git-Tag veröffentlichen.
  - [ ] Deploy-Key / Access-Token für CI & Docker-Build von MaklerChat einrichten.
- [ ] **Integration in MaklerChat:**
  - [ ] Privates Git-Repo gepinnt auf Tag in `backend/requirements.txt` aufnehmen (`real-estate-data-de @ git+https://...@v1.0.0`).
  - [ ] Composition Root einmalig in MaklerChat konfigurieren (Plattform-Credentials aus `.env`, optional Mandanten-Credentials pro Tenant).
  - [ ] `PostgresParcelCache` in MaklerChat gegen das `ParcelCache`-Protokoll hängen.
  - [ ] Bei neuer Objekt-Adresse / Einwertung automatisch `Parcel` abrufen:
    - Amtliche Grundstücksfläche, Flurstück, Bodenrichtwert & rechnerischer Bodenwert als transparente Quittung im Chat-Stream anzeigen.
    - Flurkarte (`PngMap`) als Dokument am Objekt ablegen.
    - Bei `UnknownParcel`: sauberer 1-Klick-Deep-Link zum Landesportal statt Fehlermeldung.
  - [ ] MaklerChat-Tests mit `FakeCadastre` aus `real-estate-data-de` absichern (0 externe HTTP-Calls in der Testsuite).

**Definition of Done:** MaklerChat reichert Einwertungen deutschlandweit automatisch an; jeder künftige Anbieterwechsel oder das Hinzufügen neuer Datenarten (`valuation/`, `rent/`) erfolgt ausschließlich über `real-estate-data-de`.
