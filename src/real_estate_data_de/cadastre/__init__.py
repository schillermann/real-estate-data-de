"""Cadastre domain package."""

from real_estate_data_de.cadastre.cadastre import (
    Cadastre,
    FakeCadastre,
    FakeLandValues,
    LandValues,
)
from real_estate_data_de.cadastre.decorators import (
    ActiveCadastre,
    CachedCadastre,
    EnrichedCadastre,
    FallbackCadastre,
    MemoryCache,
    MergedCadastre,
    ParcelCache,
    RegionalCadastre,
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
    MergedParcel,
    Parcel,
    UnknownParcel,
    ValuedParcel,
)
from real_estate_data_de.cadastre.region import (
    PostalPrefix,
    PostalRange,
    Region,
    UnionRegion,
)
from real_estate_data_de.cadastre.wfs import WfsLandValues, WfsSource

__all__ = [
    "ActiveCadastre",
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
    "MergedCadastre",
    "MergedParcel",
    "OgcCadastre",
    "OgcSource",
    "Parcel",
    "ParcelCache",
    "PostalPrefix",
    "PostalRange",
    "Region",
    "RegionalCadastre",
    "UnionRegion",
    "UnknownLandValue",
    "UnknownParcel",
    "ValuedParcel",
    "WfsLandValues",
    "WfsSource",
    "hessen_alkis",
    "hessen_boris",
    "hessen_cadastre",
]
