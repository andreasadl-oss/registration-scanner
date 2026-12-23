"""data/list.json: one compact row per record with a page, rendered by static/list.js.

    {"registries": [{"registry", "name"}], "rules": [{"rule", "name"}], "precisions": [...],
     "study_types": [...], "sections": [...], "fields": [...], "rows": [[...]]}

A row holds the values of `fields` in order. `registry`, `rules`, `study_type`,
`lag_precision` and `section` are indexes into the lists above, so 100k+ rows stay small.

A record is in exactly one section, and a record with a Flag is always in one of
the first two, whatever the Flag, so no Flag drops out of view:

    flagged             it has a Flag and is not a Pre-mandate Study
    pre_mandate         it has a Flag and is a Pre-mandate Study
    order_undetermined  it is Order Undetermined and has no Flag
"""

from __future__ import annotations

from ..dates import Precision
from ..records import StudyType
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
    "lag_min_days",  # for buckets and sorting only: a lower bound, never shown as the lag
    "study_type",
    "section",
]
_PRECISIONS = [p.value for p in Precision]
_STUDY_TYPES = [*(t.value for t in StudyType), None]  # None: not stated
_FLAGGED, _PRE_MANDATE, _ORDER_UNDETERMINED = SECTIONS = [
    "flagged",
    "pre_mandate",
    "order_undetermined",
]


def _date(field: dict | None) -> str | None:
    return field["date"] if field else None


def _section(record: dict, record_flags: list[dict]) -> str:
    if not record_flags:
        return _ORDER_UNDETERMINED
    return _PRE_MANDATE if record["pre_mandate_study"] else _FLAGGED


def list_data(records: list[dict], flags: dict[tuple[str, str], list[dict]]) -> dict:
    """`records` are the records with a page: each has a Flag or is Order Undetermined."""
    registries = sorted({r["registry"] for r in records})
    # In the order the dataset raises them; a rule can appear twice on one record.
    rules = list(dict.fromkeys(f["rule"] for r in records for f in flags.get(key(r), [])))
    return {
        "registries": [{"registry": r, "name": wording.registry_text(r).name} for r in registries],
        "rules": [{"rule": r, "name": wording.rule_text(r).name} for r in rules],
        "precisions": _PRECISIONS,
        "study_types": _STUDY_TYPES,
        "sections": SECTIONS,
        "fields": FIELDS,
        "rows": [
            [
                registries.index(r["registry"]),
                r["id"],
                [rules.index(f["rule"]) for f in flags.get(key(r), [])],
                _date(r["registration_date"]),
                _date(r["start_date"]),
                int(wording.is_inferred(r["start_date_basis"])),
                r["registration_lag"],
                _PRECISIONS.index(r["compared_precision"]) if r["compared_precision"] else None,
                r["registration_lag_min_days"],
                _STUDY_TYPES.index(r["study_type"]),
                SECTIONS.index(_section(r, flags.get(key(r), []))),
            ]
            for r in records
        ],
    }
