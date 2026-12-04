# real-estate-data-de

**Eine einzige, einheitliche Schnittstelle für amtliche Grundstücksdaten aus allen deutschen Bundesländern — egal ob kostenfrei (Open Data) oder kommerziell.**

---

## Das Problem

Wer in Deutschland offizielle Daten zu einem Grundstück braucht — etwa die **amtliche Grundstücksfläche**, das **Flurstückskennzeichen**, die **Flurkarte** oder den aktuellen **Bodenrichtwert** — steht vor einem Flickenteppich:

- Jedes der 16 Bundesländer betreibt eigene Portale, eigene Formate und eigene Schnittstellen.
- Manche Bundesländer (wie Hessen oder NRW) stellen Daten kostenlos als *Open Data* bereit, andere nur über kostenpflichtige kommerzielle Anbieter.
- Für jede Quelle müssten Zugangsdaten, Abfrageformate und Ausnahmefälle separat gepflegt werden.

## Die Lösung

`real-estate-data-de` bündelt diese heterogene Landschaft hinter **einem einzigen, einheitlichen Zugang** nach den Prinzipien von **Elegant Objects** (Yegor Bugayenko):

1. **Adresse rein:** Zum Beispiel *Steubenstraße 24, 65189 Wiesbaden*.
2. **Deklarative Dekorator-Komposition:** Kostenfreie Open-Data-Quellen werden bevorzugt; mehrstufiges Caching (`MemoryCache` + `PostgresParcelCache`) vermeidet redundante API-Aufrufe.
3. **Klare Antwort raus:** Amtliche Fläche (`465 m²`), Flurstück (`2/9`), Bodenrichtwert (`1100 €/m²`), rechnerischer Bodenwert (`511500 €`), Flurkarte (`PngMap`) und Lizenz-Attribution — oder bei unbekannten Adressen ein sauberer **1-Klick-Deep-Link** zum zuständigen Landesportal.

---

## Installation (privates Git-Repository, gepinnter Tag)

```bash
# Per SSH Deploy-Key (z. B. in CI / Docker-Build):
pip install "real-estate-data-de @ git+ssh://git@github.com/schillermann/real-estate-data-de.git@v1.0.0"

# Per Personal Access Token (z. B. in backend/requirements.txt):
# real-estate-data-de @ git+https://${GH_TOKEN}@github.com/schillermann/real-estate-data-de.git@v1.0.0
```

---

## Quickstart & Composition Root

```python
from real_estate_data_de import (
    Address,
    CachedCadastre,
    CitedCadastre,
    DbApiDatabase,
    EnrichedProfiles,
    LayeredCache,
    LiveEndpoint,
    MemoryCache,
    OpenAuth,
    PortalProfiles,
    PostgresParcelCache,
    RegionalPortalLink,
    WmsParcelMap,
    hessen_cadastre,
    hessen_portal,
    hessen_region,
    hessen_wms,
)

# 1. Persistenter L1/L2-Cache (z. B. mit psycopg-Verbindung aus MaklerChat)
# db = DbApiDatabase(psycopg_connection)
# cache = LayeredCache(MemoryCache(), PostgresParcelCache(db))
cache = MemoryCache()

# 2. Dekoratoren im Composition Root stapeln (0 GIS-Details in der Anwendung)
endpoint = LiveEndpoint(OpenAuth())
cadastre = CachedCadastre(hessen_cadastre(endpoint), cache)
cited = CitedCadastre(cadastre, "© HVBG (dl-zero-de/2.0)", hessen_portal())
maps = WmsParcelMap(hessen_wms(), endpoint)
profiles = PortalProfiles(
    EnrichedProfiles(cited, maps),
    RegionalPortalLink([(hessen_region(), hessen_portal())]),
)

# 3. Einheitliche Abfrage: Fläche, Flurstück, BRW, Bodenwert, Flurkarte & Deep-Link
profile = profiles.at(Address("Steubenstraße 24", "65189", "Wiesbaden"))
print(profile.summary())
```

Für Offline-Tests in anbindenden Anwendungen stehen kolokalisierte Fakes ohne HTTP-Calls bereit (`FakeCadastre`, `FakeParcelMaps`, `FakeProfiles`, `FakeSqlDatabase`).

---

## Quellen- & Lizenz-Übersicht

| Bundesland / Anbieter | Datenart | Schnittstelle | Lizenz / Attribution |
| :--- | :--- | :--- | :--- |
| **Hessen (HVBG)** | ALKIS, BORIS, WMS | OGC API Features, WFS, WMS | `dl-zero-de/2.0` (*© HVBG*) |
| **NRW (Geobasis NRW)** | ALKIS, BORIS, WMS | OGC API Features, WFS, WMS | `dl-zero-de/2.0` |
| **Berlin (GDI Berlin)** | ALKIS, WMS | OGC API Features, WMS | `dl-de/zero-2-0` |
| **Hamburg (LGV)** | ALKIS, WMS | OGC API Features, WMS | `dl-de/by-2-0` |
| **BW, RLP, SH, Sachsen** | ALKIS | OGC API Features | Landes-Open-Data |
| **onmaps / DEUKOS** | Bundesweit (inkl. Bayern) | Commercial JSON API | Kommerzielle Lizenz |

---

## Erweiterungs-Blueprint für neue Fachbereiche (`valuation/`, `rent/`)

Neue Datenarten (z. B. `valuation/` für Marktwerte oder `rent/` für Mietspiegel) docken als eigenständige Feature-Packages unter `src/real_estate_data_de/` an — ohne bestehende Verträge in `cadastre/`, `maps/` oder `profile/` anzufassen:

1. **Protokolle definieren:** Ein kleines Ergebnis-Protokoll (max. 4 Methoden, z. B. `MarketValuation` / `RentIndex`) und ein Quellen-Protokoll (`Valuations.at(address)` / `RentIndices.at(address)`).
2. **Null Object & Fake kolokalisieren:** `UnknownValuation` / `FakeValuations` direkt im Fach-Package — niemals `None` zurückgeben, niemals `unittest.mock` verwenden.
3. **Konkrete Quellen injizieren:** Bestehendes `HttpEndpoint`, `RequestAuth` und `AddressPoint` per Konstruktor injizieren (code-freier `__init__`, max. 4 Attribute).
4. **Dekoratoren stapeln:** `Cached*`, `Fallback*`, `Regional*`, `Active*` und `Timed*` dekorieren das neue Protokoll identisch zu `Cadastre`, `ParcelMaps` und `PropertyProfiles`.
5. **Architektur-Wächter prüfen:** `pytest && ruff check . && pyright` stellt sicher, dass alle Elegant-Objects-Regeln automatisch eingehalten werden.

---

## Weiterführende Dokumente

- **[CHANGELOG.md](./CHANGELOG.md)** — Versionshistorie nach Keep a Changelog
- **[ROADMAP.md](./ROADMAP.md)** — Phasenübersicht bis `v1.0.0`
- **[plan.md](./plan.md)** — Technischer Architektur- und Detailplan
