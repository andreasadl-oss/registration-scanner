"""Registry sources, keyed by name. Add a new registry here."""

from .base import RegistrySource, store
from .clinicaltrials_gov import ClinicalTrialsGovSource
from .eudract import EudraCTSource

SOURCES: dict[str, type] = {
    ClinicalTrialsGovSource.name: ClinicalTrialsGovSource,
    EudraCTSource.name: EudraCTSource,
}

__all__ = ["RegistrySource", "SOURCES", "store"]
