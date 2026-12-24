"""data/flags.json.gz: the published Flag dataset.

The pipeline's dataset (see ../dataset.py) without its `links` and limited to the records with a page,
plus the rules whose Flags are left out because they are not hand-checked yet (`rules_left_out`), the notice, the terms and the attribution, because the file is reused without the site.
It is gzipped because it is by far the largest file at full registry size (docs/site-scale.md).
"""

from __future__ import annotations

from . import wording

PATH = "data/flags.json.gz"  # from the site root


def download_data(data: dict, shown: list[dict], sources: list[dict], withheld: list[str]) -> dict:
    return {
        "snapshot_date": data["snapshot_date"],
        "notice": f"{wording.NOTICE} {wording.DATA_TERMS}",
        "attribution": [
            {"source": s["text"].attribution, "fetched": s["fetched"], "terms": s["text"].terms_url}
            for s in sources
        ],
        "modifications": wording.MODIFICATIONS,
        "rules_left_out": withheld,
        "sources": data["sources"],
        "records": shown,
        "flags": data["flags"],
    }
