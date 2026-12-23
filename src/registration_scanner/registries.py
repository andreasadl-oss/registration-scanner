"""Registry display names, for text people read. Data uses the keys ("clinicaltrials_gov")."""

from __future__ import annotations

_NAMES = {
    "clinicaltrials_gov": "ClinicalTrials.gov",
    "eudract": "EU Clinical Trials Register",
}


def registry_name(registry: str) -> str:
    """The registry's display name, or its key if it has none yet."""
    return _NAMES.get(registry, registry)
