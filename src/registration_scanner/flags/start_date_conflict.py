"""Conflict Flag: two Linked Registry Records give different actual start dates.

Only published actual start dates are compared (ADR 0002): both records' start
dates must be typed actual. An anticipated start, a start published with no
type, or a start the pipeline infers (EudraCT's authorisation stand-in) never
raises this Flag. Nor does the EU start of a CTIS trial that is not known to run
in the EU/EEA only (the other registry gives the worldwide start), or one that looks
reset in the trial's transition from EudraCT.

Dates are compared at the precision both share: "2019-02" and "2019-02-11"
agree; "2019-02-11" and "2019-02-12" do not. One Flag is raised per Linked
pair (not one per record), listing both records, both values as published and
both records' public pages. A pair Linked from both sides still gets one Flag.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator

from ..dates import DateType, Precision, difference, shared_precision
from ..records import RegistryRecord
from .base import Flag, FlagContext

RULE = "start_date_conflict"


@dataclass
class _LinkedPair:
    """Two Linked Registry Records, in registry/ID order, and every reference that Links them."""

    a: RegistryRecord
    b: RegistryRecord
    via: set[str] = field(default_factory=set)


def _entry(r: RegistryRecord) -> dict:
    start = r.start_date.to_json()
    return {"registry": r.registry, "id": r.id, "start_date": start.pop("date"), **start, "url": r.url}


def _is_comparable(r: RegistryRecord) -> bool:
    start = r.start_date
    return start is not None and start.date.type is DateType.ACTUAL and not start.basis.may_miss_earlier_start


def rule(ctx: FlagContext) -> Iterator[Flag]:
    linked: dict[tuple, _LinkedPair] = {}
    for link in ctx.links:
        a, b = sorted((link.source, link.target), key=lambda r: (r.registry, r.id))
        key = ((a.registry, a.id), (b.registry, b.id))
        linked.setdefault(key, _LinkedPair(a, b)).via.add(link.via)

    for key in sorted(linked):
        pair = linked[key]
        a, b = pair.a, pair.b
        if not (_is_comparable(a) and _is_comparable(b)):
            continue
        start_a, start_b = a.start_date.date, b.start_date.date
        precision = shared_precision(start_a, start_b)
        gap = abs(difference(start_a, start_b, precision))
        if gap == 0:
            continue
        measures = {"start_date_difference_days": gap} if precision is Precision.DAY else {}
        yield Flag(
            rule=RULE,
            records=(a, b),
            values={
                "start_dates": [_entry(a), _entry(b)],
                "compared_at": precision.value,
                "linked_via": sorted(pair.via),
            },
            description=(
                "Linked Registry Records give different actual start dates: "
                f"{start_a.iso()} ({a.registry} {a.id}) and "
                f"{start_b.iso()} ({b.registry} {b.id})"
            ),
            measures=measures,
        )
