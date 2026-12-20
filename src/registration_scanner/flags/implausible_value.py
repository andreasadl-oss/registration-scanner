"""Implausible Value Flag: a field that is impossible or ambiguous as published.

"Future" is judged against the snapshot date, never the wall clock, so a
snapshot always yields the same Flags.
"""

from __future__ import annotations

from typing import Iterator

from ..dates import (
    DateType,
    Precision,
    RegistryDate,
    UnparsedDate,
    difference,
    is_ambiguous_day_month,
    is_impossible_date,
)
from ..records import RegistryRecord
from .base import Flag, FlagContext

RULE = "implausible_value"

# Start dates before this year are implausible for registry records.
EARLIEST_PLAUSIBLE_START_YEAR = 1990


def _flag(record: RegistryRecord, implausibility: str, values: dict, description: str) -> Flag:
    return Flag(
        rule=RULE,
        records=(record,),
        values=values,
        description=description,
        measures={"implausibility": implausibility},
    )


def _label(field: str, type: DateType | None) -> str:
    name = field.replace("_", " ")
    return f"{type.value.capitalize()} {name}" if type else name.capitalize()


def _future_start(record: RegistryRecord, snapshot: RegistryDate) -> Iterator[Flag]:
    start = record.start_date
    # An anticipated start in the future is a plan, not an error.
    if start is None or start.type is DateType.ANTICIPATED:
        return
    # Compared at the start date's own precision: "2026-12" in a December
    # snapshot may already have happened, so a tie is not future.
    if difference(start, snapshot, start.precision) <= 0:
        return
    start_type = start.type.value if start.type else None
    yield _flag(
        record,
        "future_start_date",
        {
            "field": "start_date",
            "published": start.iso(),
            "start_date_type": start_type,
            "snapshot_date": snapshot.iso(),
        },
        f"{_label("start_date", start.type)} {start.iso()} is after the snapshot date {snapshot.iso()}",
    )


def _start_before_1990(record: RegistryRecord) -> Iterator[Flag]:
    start = record.start_date
    # The year is known at every precision, so "1987-06" and "1987" both count.
    if start is None or start.year >= EARLIEST_PLAUSIBLE_START_YEAR:
        return
    yield _flag(
        record,
        "start_date_before_1990",
        {
            "field": "start_date",
            "published": start.iso(),
            "start_date_type": start.type.value if start.type else None,
        },
        f"{_label("start_date", start.type)} {start.iso()} is before {EARLIEST_PLAUSIBLE_START_YEAR}",
    )


def _unreadable_dates(record: RegistryRecord) -> Iterator[Flag]:
    for d in record.unparsed_dates:
        if is_ambiguous_day_month(d.published):
            implausibility, problem = "ambiguous_day_month", "has an ambiguous day/month order"
        elif is_impossible_date(d.published):
            implausibility, problem = "impossible_date", "is not a calendar date"
        else:
            continue
        yield _flag(
            record,
            implausibility,
            {
                "field": d.field,
                "published": d.published,
                f"{d.field}_type": d.type.value if d.type else None,
            },
            f"{_label(d.field, d.type)} {d.published} {problem}",
        )


def rule(ctx: FlagContext) -> Iterator[Flag]:
    d = ctx.snapshot_date
    snapshot = RegistryDate(d.year, d.month, d.day, Precision.DAY)
    for record in ctx.records:
        yield from _future_start(record, snapshot)
        yield from _start_before_1990(record)
        yield from _unreadable_dates(record)
