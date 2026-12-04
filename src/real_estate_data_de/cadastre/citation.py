"""Legal attribution and portal deep-link decorators for Parcel and Cadastre."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, final
from urllib.parse import quote_plus

from real_estate_data_de.address.address import Address
from real_estate_data_de.cadastre.cadastre import Cadastre
from real_estate_data_de.cadastre.parcel import Parcel, UnknownParcel
from real_estate_data_de.cadastre.region import Region


class PortalLink(Protocol):
    """Builds a direct deep-link to a regional cadastral web portal."""

    def url_for(self, address: Address) -> str: ...


@final
class EmptyPortalLink:
    """Null object returning no portal deep-link."""

    def url_for(self, address: Address) -> str:
        """Return empty portal URL."""
        return ""


@final
class TemplatePortalLink:
    """Formats a portal search URL template using a URL-encoded address query."""

    def __init__(self, template: str) -> None:
        self._template = template

    def url_for(self, address: Address) -> str:
        """Return portal deep-link with URL-encoded address query."""
        return self._template.format(query=quote_plus(address.query()))


@final
class RegionalPortalLink:
    """Decorator selecting the matching regional PortalLink for an address."""

    def __init__(self, routes: Sequence[tuple[Region, PortalLink]]) -> None:
        self._routes = routes

    def url_for(self, address: Address) -> str:
        """Return first non-empty portal URL for a matching region."""
        for region, link in self._routes:
            if region.matches(address):
                url = link.url_for(address)
                if url:
                    return url
        return ""


class CitedParcel(Protocol):
    """Parcel decorated with legal license attribution and optional portal deep-link."""

    def parcel(self) -> Parcel: ...

    def attribution(self) -> str: ...

    def portal_url(self) -> str: ...


@final
class AttributedParcel:
    """Known parcel wrapped with source attribution and optional portal link."""

    def __init__(self, parcel: Parcel, attribution: str, portal_url: str = "") -> None:
        self._parcel = parcel
        self._attribution = attribution
        self._portal_url = portal_url

    def parcel(self) -> Parcel:
        """Return wrapped Parcel."""
        return self._parcel

    def attribution(self) -> str:
        """Return legal data attribution notice."""
        return self._attribution

    def portal_url(self) -> str:
        """Return optional regional portal deep-link."""
        return self._portal_url


@final
class PortalFallbackParcel:
    """Unknown parcel paired with a 1-click portal deep-link as last resort."""

    def __init__(self, portal_url: str, attribution: str = "") -> None:
        self._portal_url = portal_url
        self._attribution = attribution

    def parcel(self) -> Parcel:
        """Return UnknownParcel."""
        return UnknownParcel()

    def attribution(self) -> str:
        """Return optional portal attribution."""
        return self._attribution

    def portal_url(self) -> str:
        """Return direct 1-click portal search deep-link."""
        return self._portal_url


class CitedSource(Protocol):
    """Queries parcels together with legal attribution and portal deep-links."""

    def at(self, address: Address) -> CitedParcel: ...


@final
class CitedCadastre:
    """Decorator attaching legal attribution and portal deep-link to any Cadastre."""

    def __init__(self, origin: Cadastre, attribution: str, portal: PortalLink) -> None:
        self._origin = origin
        self._attribution = attribution
        self._portal = portal

    def at(self, address: Address) -> CitedParcel:
        """Query origin and wrap known or unknown results with attribution and deep-link."""
        parcel = self._origin.at(address)
        url = self._portal.url_for(address)
        if parcel.known():
            return AttributedParcel(parcel, self._attribution, url)
        return PortalFallbackParcel(url, self._attribution)


@final
class FallbackCitedCadastre:
    """Decorator falling back to a secondary CitedSource when primary is unknown."""

    def __init__(self, primary: CitedSource, secondary: CitedSource) -> None:
        self._primary = primary
        self._secondary = secondary

    def at(self, address: Address) -> CitedParcel:
        """Return primary when known, else secondary (keeping primary deep-link if needed)."""
        first = self._primary.at(address)
        if first.parcel().known():
            return first
        second = self._secondary.at(address)
        if second.parcel().known() or second.portal_url():
            return second
        return first


@final
class RegionalCitedCadastre:
    """Decorator routing lookups to regional CitedSources with per-state attribution."""

    def __init__(self, routes: Sequence[tuple[Region, CitedSource]]) -> None:
        self._routes = routes

    def at(self, address: Address) -> CitedParcel:
        """Query matching regional CitedSources in order, preserving first portal link."""
        fallback: CitedParcel = PortalFallbackParcel("")
        for region, source in self._routes:
            if not region.matches(address):
                continue
            candidate = source.at(address)
            if candidate.parcel().known():
                return candidate
            if not fallback.portal_url() and candidate.portal_url():
                fallback = candidate
        return fallback
