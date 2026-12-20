"""Registry sources, keyed by name. Add a new registry here."""

from .base import RegistrySource, store
from .clinicaltrials_gov import ClinicalTrialsGovSource

SOURCES: dict[str, type] = {
    ClinicalTrialsGovSource.name: ClinicalTrialsGovSource,
}

__all__ = ["RegistrySource", "SOURCES", "store"]
