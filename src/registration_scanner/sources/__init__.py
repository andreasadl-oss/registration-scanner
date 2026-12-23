"""Registry sources, keyed by name. Add a new registry here."""

from .base import RegistrySource, store
from .clinicaltrials_gov import ClinicalTrialsGovSource
from .ctis import CTISSource
from .drks import DRKSSource
from .eudract import EudraCTSource
from .isrctn import ISRCTNSource

SOURCES: dict[str, type] = {
    ClinicalTrialsGovSource.name: ClinicalTrialsGovSource,
    CTISSource.name: CTISSource,
    DRKSSource.name: DRKSSource,
    EudraCTSource.name: EudraCTSource,
    ISRCTNSource.name: ISRCTNSource,
}

__all__ = ["RegistrySource", "SOURCES", "store"]
