"""Cadastre domain package."""

from real_estate_data_de.cadastre.cadastre import (
    Cadastre,
    FakeCadastre,
    FakeLandValues,
    LandValues,
)
from real_estate_data_de.cadastre.decorators import (
    CachedCadastre,
    EnrichedCadastre,
    FallbackCadastre,
    MemoryCache,
    ParcelCache,
)
from real_estate_data_de.cadastre.hessen import hessen_alkis, hessen_boris, hessen_cadastre
from real_estate_data_de.cadastre.land_value import (
    KnownLandValue,
    LandValue,
    UnknownLandValue,
)
from real_estate_data_de.cadastre.ogc import OgcCadastre, OgcSource
from real_estate_data_de.cadastre.parcel import (
    KnownParcel,
    Parcel,
    UnknownParcel,
    ValuedParcel,
)
from real_estate_data_de.cadastre.wfs import WfsLandValues, WfsSource

__all__ = [
    "CachedCadastre",
    "Cadastre",
    "EnrichedCadastre",
    "FakeCadastre",
    "FakeLandValues",
    "FallbackCadastre",
    "KnownLandValue",
    "KnownParcel",
    "LandValue",
    "LandValues",
    "MemoryCache",
    "OgcCadastre",
    "OgcSource",
    "Parcel",
    "ParcelCache",
    "UnknownLandValue",
    "UnknownParcel",
    "ValuedParcel",
    "WfsLandValues",
    "WfsSource",
    "hessen_alkis",
    "hessen_boris",
    "hessen_cadastre",
]
