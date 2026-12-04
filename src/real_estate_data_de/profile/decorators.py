"""Composable PropertyProfiles decorators and colocated Fake."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, final

from real_estate_data_de.address.address import Address
from real_estate_data_de.cadastre.citation import CitedSource, PortalLink
from real_estate_data_de.maps.parcel_map import ParcelMaps
from real_estate_data_de.profile.property_profile import (
    EmptyProfile,
    KnownProfile,
    PortalProfile,
    PropertyProfile,
)


class PropertyProfiles(Protocol):
    """Queries unified, enriched property profiles for a given address."""

    def at(self, address: Address) -> PropertyProfile: ...


@final
class EnrichedProfiles:
    """Composes a CitedSource (parcel + BRW + attribution) with ParcelMaps (Flurkarte)."""

    def __init__(self, cadastre: CitedSource, maps: ParcelMaps) -> None:
        self._cadastre = cadastre
        self._maps = maps

    def at(self, address: Address) -> PropertyProfile:
        """Fetch cited parcel and, when known, enrich it with a cadastral map snippet."""
        cited = self._cadastre.at(address)
        if not cited.parcel().known():
            return EmptyProfile(cited.portal_url(), cited.attribution())
        return KnownProfile(cited, self._maps.at(address))


@final
class FallbackProfiles:
    """Decorator falling back to a secondary PropertyProfiles when primary is unknown."""

    def __init__(self, primary: PropertyProfiles, secondary: PropertyProfiles) -> None:
        self._primary = primary
        self._secondary = secondary

    def at(self, address: Address) -> PropertyProfile:
        """Return primary when known, else secondary (keeping primary deep-link if needed)."""
        first = self._primary.at(address)
        if first.known():
            return first
        second = self._secondary.at(address)
        if second.known() or second.cited_parcel().portal_url().strip():
            return second
        return first


@final
class PortalProfiles:
    """Decorator guaranteeing a 1-click PortalLink deep-link on every PropertyProfile."""

    def __init__(self, origin: PropertyProfiles, portal: PortalLink) -> None:
        self._origin = origin
        self._portal = portal

    def at(self, address: Address) -> PropertyProfile:
        """Attach regional 1-click portal deep-link when wrapped profile lacks one."""
        return PortalProfile(self._origin.at(address), self._portal.url_for(address))


@final
class FakeProfiles:
    """In-memory fake PropertyProfiles for deterministic offline tests (0 HTTP calls)."""

    def __init__(self, profiles: Mapping[str, PropertyProfile]) -> None:
        self._profiles = profiles

    def at(self, address: Address) -> PropertyProfile:
        """Return configured PropertyProfile or EmptyProfile."""
        return self._profiles.get(address.key(), EmptyProfile())
