"""Implausible Value Flag: a field that is impossible or ambiguous as published.

"Future" is judged against the snapshot date, never the wall clock, so a
snapshot always yields the same Flags.

A start date the pipeline infers (EudraCT's authorisation stand-in) is judged like
any other, so nothing implausible is dropped silently. Its Flag gives the date as
`inferred` instead of `published`, is marked `start_date_inferred` and carries the
same caveat as in Retrospective Registration.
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
from ..records import RegistryRecord, StartDate
from .base import INFERRED_START_CAVEAT, Flag, FlagContext

RULE = "implausible_value"

# Start dates before this year are implausible for registry records.
EARLIEST_PLAUSIBLE_START_YEAR = 1990


class Implausibility(Enum):
    """What is implausible about the value; published as the Flag's `implausibility`."""

    FUTURE_START_DATE = "future_start_date"
    START_DATE_BEFORE_1990 = "start_date_before_1990"
    AMBIGUOUS_DAY_MONTH = "ambiguous_day_month"
    IMPOSSIBLE_DATE = "impossible_date"


def _label(field: str, type: DateType | None) -> str:
    name = field.replace("_", " ")
    return f"{type.value.capitalize()} {name}" if type else name.capitalize()


def _start_flag(
    record: RegistryRecord, start: StartDate, implausibility: Implausibility, problem: str, **values
) -> Flag:
    """A Flag on a start date that was read; `values` are what it was compared with."""
    date = start.date
    return Flag(
        rule=RULE,
        records=(record,),
        values={
            "field": "start_date",
            "inferred" if start.is_inferred else "published": date.iso(),
            "start_date_type": type_value(date.type),
            "start_date_basis": start.basis.value,
            **values,
        },
        description=(
            f"{_label('start_date', date.type)} {date.iso()} {problem}"
            f"{INFERRED_START_CAVEAT if start.is_inferred else ''}"
        ),
        measures={
            "implausibility": implausibility.value,
            "start_date_inferred": start.is_inferred,
        },
    )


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
    yield _start_flag(
        record,
        record.start_date,
        Implausibility.FUTURE_START_DATE,
        f"is after the snapshot date {snapshot.iso()}",
        snapshot_date=snapshot.iso(),
    )


def _start_before_1990(record: RegistryRecord) -> Iterator[Flag]:
    start = record.start_date.date if record.start_date else None
    # The year is known at every precision, so "1987-06" and "1987" both count.
    if start is None or start.year >= EARLIEST_PLAUSIBLE_START_YEAR:
        return
    yield _start_flag(
        record,
        record.start_date,
        Implausibility.START_DATE_BEFORE_1990,
        f"is before {EARLIEST_PLAUSIBLE_START_YEAR}",
    )


def _unreadable_dates(record: RegistryRecord) -> Iterator[Flag]:
    for d in record.unparsed_dates:
        if is_ambiguous_day_month(d.published):
            implausibility, problem = Implausibility.AMBIGUOUS_DAY_MONTH, "has an ambiguous day/month order"
        elif is_impossible_date(d.published):
            implausibility, problem = Implausibility.IMPOSSIBLE_DATE, "is not a calendar date"
        else:
            continue
        yield Flag(
            rule=RULE,
            records=(record,),
            values={
                "field": d.field,
                "published": d.published,
                f"{d.field}_type": type_value(d.type),
            },
            description=f"{_label(d.field, d.type)} {d.published} {problem}",
            measures={"implausibility": implausibility.value},
        )


def rule(ctx: FlagContext) -> Iterator[Flag]:
    d = ctx.snapshot_date
    snapshot = RegistryDate(d.year, d.month, d.day, Precision.DAY)
    for record in ctx.records:
        yield from _future_start(record, snapshot)
        yield from _start_before_1990(record)
        yield from _unreadable_dates(record)
