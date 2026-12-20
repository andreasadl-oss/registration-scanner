"""Retrospective Registration: Registration Lag > 0 at the precision both dates share.

A tie at month or year precision is Order Undetermined and never raises this Flag.
The Flag always states which kind of start date it used: its anticipated/actual
type and the published field(s) it was taken from (`start_date_basis`).
"""

from __future__ import annotations

from typing import Iterator

from ..dates import Precision, type_value
from ..records import StudyType
from ..measures import is_pre_mandate_study, registration_timing
from .base import Flag, FlagContext

RULE = "retrospective_registration"

_UNITS = {Precision.DAY: "day", Precision.MONTH: "month", Precision.YEAR: "year"}


def _amount(lag: int, precision: Precision) -> str:
    unit = _UNITS[precision]
    return f"{lag} {unit}{'' if lag == 1 else 's'}"


def _start_kind(type: str | None, basis: str | None) -> str:
    """How the description names the start date: by its type, else by its basis."""
    if type:
        return f"{type} start date"
    if basis:
        return f"start date, taken from the {basis}"
    return "start date"


def rule(ctx: FlagContext) -> Iterator[Flag]:
    for record in ctx.records:
        timing = registration_timing(record)
        if timing is None or timing.lag <= 0:
            continue
        start_type = type_value(record.start_date.type)
        compared = (
            "" if timing.precision is Precision.DAY else f" (compared by {timing.precision.value})"
        )
        yield Flag(
            rule=RULE,
            records=(record,),
            values={
                "registration_date": record.registration_date.iso(),
                "start_date": record.start_date.iso(),
                "start_date_type": start_type,
                "start_date_basis": record.start_date_basis,
                "study_type": record.study_type.value if record.study_type else None,
            },
            description=(
                f"Registration date {_amount(timing.lag, timing.precision)} after "
                f"{_start_kind(start_type, record.start_date_basis)}{compared}"
            ),
            measures={
                "compared_precision": timing.precision.value,
                "registration_lag": timing.lag,  # in units of compared_precision
                "registration_lag_days": timing.lag_days,
                # Reported separately: registering afterwards was then expected.
                "pre_mandate_study": is_pre_mandate_study(record),
                # Registering observational studies is mostly optional, so only
                # interventional Flags are shown unless the dashboard asks for all.
                "shown_by_default": record.study_type is StudyType.INTERVENTIONAL,
            },
        )
