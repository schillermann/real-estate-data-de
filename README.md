# real-estate-data-de

**Eine einzige, einheitliche Schnittstelle für amtliche Grundstücksdaten aus allen deutschen Bundesländern — egal ob kostenfrei (Open Data) oder kommerziell.**

---

## Das Problem

Wer in Deutschland offizielle Daten zu einem Grundstück braucht — etwa die **amtliche Grundstücksfläche**, das **Flurstückskennzeichen** oder den aktuellen **Bodenrichtwert** — steht vor einem Flickenteppich:

- Jedes der 16 Bundesländer betreibt eigene Portale, eigene Formate und eigene Schnittstellen.
- Manche Bundesländer (wie Hessen oder NRW) stellen Daten kostenlos als *Open Data* bereit, andere nur über kostenpflichtige kommerzielle Anbieter.
- Für jede Quelle müssten Zugangsdaten, Abfrageformate und Ausnahmefälle separat gepflegt werden.

## Die Lösung

`real-estate-data-de` bündelt diese heterogene Landschaft hinter **einem einzigen, einheitlichen Zugang**:

1. **Adresse rein:** Zum Beispiel *Steubenstraße 24, 65189 Wiesbaden*.
2. **Einheitliche Abfrage:** Das System wählt automatisch die passende Datenquelle (z. B. kostenlose Landesdaten zuerst, kommerzielle Quelle nur als Rückfall-Ebene).
3. **Klare Antwort raus:** Amtliche Fläche (`465 m²`), Flurstück (`2/9`), Bodenrichtwert (`1.100 €/m²`) und rechnerischer Bodenwert (`511.500 €`) — immer im selben Format, unabhängig vom Anbieter dahinter.

## Warum dieser Ansatz überzeugt

- **Anbieterunabhängig:** Ein Wechsel von einem kostenlosen Landesdienst zu einem kommerziellen Anbieter erfordert keine Änderung in den anbindenden Anwendungen.
- **Kostenkontrolle eingebaut:** Kostenfreie Open-Data-Quellen werden bevorzugt; ein integrierter Zwischenspeicher (Cache) vermeidet unnötige Mehrfachabfragen bei kostenpflichtigen Diensten.
- **Schrittweise erweiterbar:** Gestartet wird mit einem voll funktionsfähigen **MVP für Hessen** (ALKIS-Flurstücke & BORIS-Bodenrichtwerte). Weitere Bundesländer, Flurkarten und künftige Datenarten (z. B. Marktwerte oder Mietspiegel) lassen sich später nahtlos ergänzen.
- **Verlässliche Antworten statt Abstürze:** Wenn für eine Adresse keine Daten vorliegen, liefert die Schnittstelle eine klare „Unbekannt“-Antwort statt technischer Fehlermeldungen.

## Nächste Schritte & Entwicklungsplan

Den vollständigen Ausbauplan von der ersten Hessen-Version bis zur bundesweiten Produktionsreife finden Sie in der **[Roadmap (ROADMAP.md)](./ROADMAP.md)**.
