"""Implausible Value Flag: a field that is impossible or ambiguous as published.

"Future" is judged against the snapshot date, never the wall clock, so a
snapshot always yields the same Flags.
"""

from __future__ import annotations

from typing import Iterator

from ..dates import DateType, Precision, RegistryDate, difference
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


def _start_label(start: RegistryDate) -> str:
    return f"{start.type.value.capitalize()} start date" if start.type else "Start date"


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
        f"{_start_label(start)} {start.iso()} is after the snapshot date {snapshot.iso()}",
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
        f"{_start_label(start)} {start.iso()} is before {EARLIEST_PLAUSIBLE_START_YEAR}",
    )


def rule(ctx: FlagContext) -> Iterator[Flag]:
    d = ctx.snapshot_date
    snapshot = RegistryDate(d.year, d.month, d.day, Precision.DAY)
    for record in ctx.records:
        yield from _future_start(record, snapshot)
        yield from _start_before_1990(record)
