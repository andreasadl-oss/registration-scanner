"""Conflict Flag: two Linked Registry Records give different start dates.

Dates are compared at the precision both share: "2019-02" and "2019-02-11"
agree; "2019-02-11" and "2019-02-12" do not. One Flag is raised per Linked
pair (not one per record), listing both records, both values as published and
both records' public pages. A pair Linked from both sides still gets one Flag.
"""

from __future__ import annotations

from typing import Iterator

from ..dates import Precision, RegistryDate
from ..records import RegistryRecord
from .base import Flag, FlagContext

RULE = "start_date_conflict"

_ORDER = [Precision.YEAR, Precision.MONTH, Precision.DAY]


def _shared_precision(a: RegistryDate, b: RegistryDate) -> Precision:
    return min(a.precision, b.precision, key=_ORDER.index)


def _at(d: RegistryDate, precision: Precision) -> tuple:
    return (d.year, d.month, d.day)[: _ORDER.index(precision) + 1]


def _entry(r: RegistryRecord) -> dict:
    d = r.start_date
    return {
        "registry": r.registry,
        "id": r.id,
        "start_date": d.iso(),
        "precision": d.precision.value,
        "type": d.type.value if d.type else None,
        "basis": r.start_date_basis,
        "url": r.url,
    }


def rule(ctx: FlagContext) -> Iterator[Flag]:
    pairs: dict[tuple, list[str]] = {}
    records: dict[tuple, tuple[RegistryRecord, RegistryRecord]] = {}
    for link in ctx.links:
        a, b = sorted((link.source, link.target), key=lambda r: (r.registry, r.id))
        key = ((a.registry, a.id), (b.registry, b.id))
        records[key] = (a, b)
        pairs.setdefault(key, []).append(link.via)

    for key in sorted(pairs):
        a, b = records[key]
        if a.start_date is None or b.start_date is None:
            continue
        precision = _shared_precision(a.start_date, b.start_date)
        if _at(a.start_date, precision) == _at(b.start_date, precision):
            continue
        measures = {}
        if precision is Precision.DAY:
            measures["start_date_difference_days"] = abs(
                (a.start_date.as_date() - b.start_date.as_date()).days
            )
        yield Flag(
            rule=RULE,
            records=(a, b),
            values={
                "start_dates": [_entry(a), _entry(b)],
                "compared_at": precision.value,
                "linked_via": sorted(set(pairs[key])),
            },
            description=(
                "Linked Registry Records give different start dates: "
                f"{a.start_date.iso()} ({a.registry} {a.id}) and "
                f"{b.start_date.iso()} ({b.registry} {b.id})"
            ),
            measures=measures,
        )
