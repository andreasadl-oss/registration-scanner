"""data/list.json: one compact row per flagged record, rendered by static/list.js.

    {"registries": [{"registry", "name"}], "rules": [{"rule", "name"}], "precisions": [...],
     "fields": [...], "rows": [[...]]}

A row holds the values of `fields` in order. `registry`, `rules` and
`lag_precision` are indexes into the lists above, so 100k+ rows stay small.
"""

from __future__ import annotations

from ..dates import Precision
from . import wording
from .record_page import key

FIELDS = [
    "registry",
    "id",
    "rules",
    "registration_date",
    "start_date",
    "start_date_inferred",  # 1 if this project inferred it, 0 if the registry publishes it
    "lag",  # in units of lag_precision
    "lag_precision",
]
_PRECISIONS = [p.value for p in Precision]


def _date(field: dict | None) -> str | None:
    return field["date"] if field else None


def list_data(records: list[dict], flags: dict[tuple[str, str], list[dict]]) -> dict:
    flagged = [r for r in records if key(r) in flags]
    registries = sorted({r["registry"] for r in flagged})
    # In the order the dataset raises them; a rule can appear twice on one record.
    rules = list(dict.fromkeys(f["rule"] for r in flagged for f in flags[key(r)]))
    return {
        "registries": [{"registry": r, "name": wording.registry_text(r).name} for r in registries],
        "rules": [{"rule": r, "name": wording.rule_text(r).name} for r in rules],
        "precisions": _PRECISIONS,
        "fields": FIELDS,
        "rows": [
            [
                registries.index(r["registry"]),
                r["id"],
                [rules.index(f["rule"]) for f in flags[key(r)]],
                _date(r["registration_date"]),
                _date(r["start_date"]),
                int(wording.is_inferred(r["start_date_basis"])),
                r["registration_lag"],
                _PRECISIONS.index(r["compared_precision"]) if r["compared_precision"] else None,
            ]
            for r in flagged
        ],
    }
