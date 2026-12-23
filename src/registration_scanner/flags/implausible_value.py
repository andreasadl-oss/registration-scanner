"""Implausible Value Flag: a field that is impossible or ambiguous as published.

"Future" is judged against the snapshot date, never the wall clock, so a
snapshot always yields the same Flags.
"""

from __future__ import annotations

from enum import Enum
from typing import Iterator

from ..dates import (
    DateType,
    Precision,
    RegistryDate,
    difference,
    is_ambiguous_day_month,
    is_impossible_date,
    type_value,
)
from ..records import RegistryRecord
from .base import Flag, FlagContext

RULE = "implausible_value"

# Start dates before this year are implausible for registry records.
EARLIEST_PLAUSIBLE_START_YEAR = 1990


class Implausibility(Enum):
    """What is implausible about the value; published as the Flag's `implausibility`."""

    FUTURE_START_DATE = "future_start_date"
    START_DATE_BEFORE_1990 = "start_date_before_1990"
    AMBIGUOUS_DAY_MONTH = "ambiguous_day_month"
    IMPOSSIBLE_DATE = "impossible_date"


def _flag(record: RegistryRecord, implausibility: Implausibility, values: dict, description: str) -> Flag:
    return Flag(
        rule=RULE,
        records=(record,),
        values=values,
        description=description,
        measures={"implausibility": implausibility.value},
    )


def _label(field: str, type: DateType | None) -> str:
    name = field.replace("_", " ")
    return f"{type.value.capitalize()} {name}" if type else name.capitalize()


def _future_start(record: RegistryRecord, snapshot: RegistryDate) -> Iterator[Flag]:
    start = record.start_date.date if record.start_date else None
    # An anticipated start in the future is a plan, not an error. So is a future start the
    # registry publishes as "anticipated or actual": it has not happened yet (ADR 0002).
    if start is None or start.type is DateType.ANTICIPATED or record.start_date.basis.may_be_planned:
        return
    # Compared at the start date's own precision: "2026-12" in a December
    # snapshot may already have happened, so a tie is not future.
    if difference(start, snapshot, start.precision) <= 0:
        return
    yield _flag(
        record,
        Implausibility.FUTURE_START_DATE,
        {
            "field": "start_date",
            "published": start.iso(),
            "start_date_type": type_value(start.type),
            "snapshot_date": snapshot.iso(),
        },
        f"{_label('start_date', start.type)} {start.iso()} is after the snapshot date {snapshot.iso()}",
    )


def _start_before_1990(record: RegistryRecord) -> Iterator[Flag]:
    start = record.start_date.date if record.start_date else None
    # The year is known at every precision, so "1987-06" and "1987" both count.
    if start is None or start.year >= EARLIEST_PLAUSIBLE_START_YEAR:
        return
    yield _flag(
        record,
        Implausibility.START_DATE_BEFORE_1990,
        {
            "field": "start_date",
            "published": start.iso(),
            "start_date_type": type_value(start.type),
        },
        f"{_label('start_date', start.type)} {start.iso()} is before {EARLIEST_PLAUSIBLE_START_YEAR}",
    )


def _unreadable_dates(record: RegistryRecord) -> Iterator[Flag]:
    for d in record.unparsed_dates:
        if is_ambiguous_day_month(d.published):
            implausibility, problem = Implausibility.AMBIGUOUS_DAY_MONTH, "has an ambiguous day/month order"
        elif is_impossible_date(d.published):
            implausibility, problem = Implausibility.IMPOSSIBLE_DATE, "is not a calendar date"
        else:
            continue
        yield _flag(
            record,
            implausibility,
            {
                "field": d.field,
                "published": d.published,
                f"{d.field}_type": type_value(d.type),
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
