"""PropertyProfile protocol, domain objects, and pure-OOP decorators."""

from __future__ import annotations

from typing import Protocol, final

from real_estate_data_de.cadastre.citation import (
    AttributedParcel,
    CitedParcel,
    PortalFallbackParcel,
)
from real_estate_data_de.maps.parcel_map import EmptyMap, ParcelMap


class PropertyProfile(Protocol):
    """Unified enriched property profile combining parcel, valuation, attribution, and map."""

    def known(self) -> bool: ...

    def cited_parcel(self) -> CitedParcel: ...

    def parcel_map(self) -> ParcelMap: ...

    def summary(self) -> str: ...


@final
class KnownProfile:
    """Resolved property profile bundling cited parcel data and optional cadastral map."""

    def __init__(self, cited: CitedParcel, parcel_map: ParcelMap) -> None:
        self._cited = cited
        self._parcel_map = parcel_map

    def known(self) -> bool:
        """Indicate whether official parcel data was resolved."""
        return self._cited.parcel().known()

    def cited_parcel(self) -> CitedParcel:
        """Return parcel wrapped with legal attribution and optional portal deep-link."""
        return self._cited

    def parcel_map(self) -> ParcelMap:
        """Return associated cadastral map snippet (or EmptyMap)."""
        return self._parcel_map

    def summary(self) -> str:
        """Render a transparent human-readable receipt for chat streams or exposés."""
        parcel = self._cited.parcel()
        if not parcel.known():
            return EmptyProfile(self._cited.portal_url(), self._cited.attribution()).summary()
        parts: list[str] = []
        if parcel.identifier().strip():
            parts.append(f"Flurstück {parcel.identifier().strip()}")
        if parcel.area_sqm() > 0.0:
            area_text = f"{parcel.area_sqm():.2f}".rstrip("0").rstrip(".")
            parts.append(f"{area_text} m²")
        land_value = parcel.land_value()
        if land_value.known():
            brw_text = f"{land_value.euro_per_sqm():.2f}".rstrip("0").rstrip(".")
            parts.append(f"BRW {brw_text} €/m²")
            if parcel.area_sqm() > 0.0:
                worth = land_value.worth_for(parcel.area_sqm())
                worth_text = f"{worth:.2f}".rstrip("0").rstrip(".")
                parts.append(f"Bodenwert {worth_text} €")
        if self._parcel_map.present():
            parts.append("Flurkarte verfügbar")
        if self._cited.attribution().strip():
            parts.append(self._cited.attribution().strip())
        return " · ".join(parts)


@final
class EmptyProfile:
    """Null object for an unresolved address with optional 1-click portal deep-link."""

    def __init__(self, portal_url: str = "", attribution: str = "") -> None:
        self._portal_url = portal_url
        self._attribution = attribution

    def known(self) -> bool:
        """Indicate that no parcel data is available."""
        return False

    def cited_parcel(self) -> CitedParcel:
        """Return PortalFallbackParcel carrying the 1-click portal deep-link."""
        return PortalFallbackParcel(self._portal_url, self._attribution)

    def parcel_map(self) -> ParcelMap:
        """Return EmptyMap."""
        return EmptyMap()

    def summary(self) -> str:
        """Render a clean fallback message with 1-click portal deep-link when available."""
        if self._portal_url.strip():
            return f"Keine Katasterdaten gefunden — Landesportal: {self._portal_url.strip()}"
        return "Keine Katasterdaten gefunden"


@final
class MappedProfile:
    """Decorator attaching a ParcelMap to an existing PropertyProfile without unpacking it."""

    def __init__(self, origin: PropertyProfile, parcel_map: ParcelMap) -> None:
        self._origin = origin
        self._parcel_map = parcel_map

    def known(self) -> bool:
        """Delegate availability check to wrapped profile."""
        return self._origin.known()

    def cited_parcel(self) -> CitedParcel:
        """Delegate cited parcel to wrapped profile."""
        return self._origin.cited_parcel()

    def parcel_map(self) -> ParcelMap:
        """Return decorated map when present, otherwise fall back to wrapped profile's map."""
        if self._parcel_map.present():
            return self._parcel_map
        return self._origin.parcel_map()

    def summary(self) -> str:
        """Render summary reflecting the decorated cadastral map."""
        if not self._origin.known():
            return self._origin.summary()
        return KnownProfile(self._origin.cited_parcel(), self.parcel_map()).summary()


@final
class PortalProfile:
    """Decorator attaching a 1-click portal deep-link when the wrapped profile lacks one."""

    def __init__(self, origin: PropertyProfile, portal_url: str) -> None:
        self._origin = origin
        self._portal_url = portal_url

    def known(self) -> bool:
        """Delegate availability check to wrapped profile."""
        return self._origin.known()

    def cited_parcel(self) -> CitedParcel:
        """Return wrapped CitedParcel or enrich it with the fallback portal deep-link."""
        cited = self._origin.cited_parcel()
        if cited.portal_url().strip() or not self._portal_url.strip():
            return cited
        if cited.parcel().known():
            return AttributedParcel(cited.parcel(), cited.attribution(), self._portal_url)
        return PortalFallbackParcel(self._portal_url, cited.attribution())

    def parcel_map(self) -> ParcelMap:
        """Delegate map to wrapped profile."""
        return self._origin.parcel_map()

    def summary(self) -> str:
        """Return summary including the fallback 1-click portal deep-link for unknown profiles."""
        if self._origin.known():
            return self._origin.summary()
        cited = self.cited_parcel()
        return EmptyProfile(cited.portal_url(), cited.attribution()).summary()
