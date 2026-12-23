"""Which registries the dataset covers, and which known ones it does not."""

from __future__ import annotations

from collections import Counter

from . import wording

# Registries this project knows of, by source name, with why one missing from the dataset
# matters. One that is in the dataset is listed as covered and its note is not shown.
_KNOWN = {
    "clinicaltrials_gov": (
        wording.registry_text("clinicaltrials_gov").name,
        "the United States registry, also used for studies elsewhere.",
    ),
    "eudract": (
        wording.registry_text("eudract").name,
        "EudraCT records of trials of medicines in the EU and EEA.",
    ),
    "ctis": (
        "CTIS",
        "the EU's Clinical Trials Information System, which has replaced EudraCT for new trials.",
    ),
    "isrctn": ("ISRCTN", "a registry based in the United Kingdom, open to studies from any country."),
    "drks": ("DRKS", "the German Clinical Trials Register."),
    "ictrp": (
        "WHO ICTRP and the registries reachable only through it",
        "the World Health Organization's search portal combines national and regional registries, "
        "such as those of China, India, Japan, Iran, Brazil, Australia and New Zealand, and the "
        "Pan African registry. This project does not have its full dataset.",
    ),
}


def coverage(data: dict, sources: list[dict]) -> dict:
    """`sources` is what the footer shows: every registry in the dataset."""
    counts = Counter(r["registry"] for r in data["records"])
    present = {s["registry"] for s in sources}
    return {
        "covered": [
            {
                "name": _KNOWN[s["registry"]][0] if s["registry"] in _KNOWN else s["text"].name,
                "records": counts[s["registry"]],
                "fetched": s["fetched"],
            }
            for s in sources
        ],
        "uncovered": [
            {"name": name, "note": note} for key, (name, note) in _KNOWN.items() if key not in present
        ],
    }
