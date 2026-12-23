"""Which registries the dataset covers, and which known ones it does not."""

from __future__ import annotations

from collections import Counter

from ..registries import registry_name

# Registries this project knows of, by source name (see ../registries.py), with why one missing from the dataset
# matters. One that is in the dataset is listed as covered and its note is not shown.
_KNOWN = {
    "clinicaltrials_gov": "the United States registry, also used for studies elsewhere.",
    "eudract": "EudraCT records of trials of medicines in the EU and EEA.",
    "ctis": "the EU's Clinical Trials Information System, which has replaced EudraCT for new trials.",
    "isrctn": "a registry based in the United Kingdom, open to studies from any country.",
    "drks": "the German Clinical Trials Register.",
    "ictrp": (
        "the World Health Organization's search portal, and the registries reachable only through "
        "it. It combines national and regional registries, such as those of China, India, Japan, Iran, Brazil, Australia and New Zealand, and the "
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
                "name": registry_name(s["registry"]),
                "records": counts[s["registry"]],
                "fetched": s["fetched"],
            }
            for s in sources
        ],
        "uncovered": [
            {"name": registry_name(key), "note": note}
            for key, note in _KNOWN.items()
            if key not in present
        ],
    }
