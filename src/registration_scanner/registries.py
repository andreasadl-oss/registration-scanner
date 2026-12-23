"""Registry display names, for text people read. Data uses the keys ("clinicaltrials_gov").

Every registry the project knows of is named here, whether or not it has a source yet.
"""

from __future__ import annotations

_NAMES = {
    "clinicaltrials_gov": "ClinicalTrials.gov",
    "eudract": "EU Clinical Trials Register",
    "ctis": "CTIS",
    "isrctn": "ISRCTN",
    "drks": "DRKS",
    "ictrp": "WHO ICTRP",
}


def registry_name(registry: str) -> str:
    """The registry's display name, or its key if it has none yet."""
    return _NAMES.get(registry, registry)
