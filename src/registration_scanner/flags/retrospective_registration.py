"""Retrospective Registration: Registration Lag > 0 at the precision both dates share.

A tie at month or year precision is Order Undetermined and never raises this Flag.
The Flag always states which kind of start date it used: its anticipated/actual
type and the published field(s) it was taken from (`start_date_basis`). A Flag
resting on a start date the pipeline infers (EudraCT's authorisation stand-in)
is marked `start_date_inferred` and carries a caveat in its description: that
date is an authorisation date, not the start of recruitment, so it is unreliable.
"""

from __future__ import annotations

from typing import Iterator

from ..dates import Precision, type_value
from ..records import StartDate, StudyType
from ..measures import is_pre_mandate_study, registration_timing
from .base import Flag, FlagContext

RULE = "retrospective_registration"

_UNITS = {Precision.DAY: "day", Precision.MONTH: "month", Precision.YEAR: "year"}


def _amount(lag: int, precision: Precision) -> str:
    unit = _UNITS[precision]
    return f"{lag} {unit}{'' if lag == 1 else 's'}"


def _start_kind(start: StartDate) -> str:
    """How the description names the start date: by its type, else by its basis."""
    if start.date.type:
        return f"{start.date.type.value} start date"
    return f"start date, taken from the {start.basis.value}"


_INFERRED_CAVEAT = (
    ". Caveat: this start date is inferred from authorisation dates, not published as a "
    "start date, and is unreliable"
)


def rule(ctx: FlagContext) -> Iterator[Flag]:
    for record in ctx.records:
        timing = registration_timing(record)
        if timing is None or timing.lag <= 0:
            continue
        start = record.start_date
        compared = (
            "" if timing.precision is Precision.DAY else f" (compared by {timing.precision.value})"
        )
        yield Flag(
            rule=RULE,
            records=(record,),
            values={
                "registration_date": record.registration_date.iso(),
                "start_date": start.date.iso(),
                "start_date_type": type_value(start.date.type),
                "start_date_basis": start.basis.value,
                "study_type": record.study_type.value if record.study_type else None,
            },
            description=(
                f"Registration date {_amount(timing.lag, timing.precision)} after "
                f"{_start_kind(start)}{compared}"
                f"{_INFERRED_CAVEAT if start.is_inferred else ''}"
            ),
            measures={
                "compared_precision": timing.precision.value,
                "registration_lag": timing.lag,  # in units of compared_precision
                "registration_lag_days": timing.lag_days,
                "start_date_inferred": start.is_inferred,
                # Reported separately: registering afterwards was then expected.
                "pre_mandate_study": is_pre_mandate_study(record),
                # Registering observational studies is mostly optional, so only
                # interventional Flags are shown unless the dashboard asks for all.
                "shown_by_default": record.study_type is StudyType.INTERVENTIONAL,
            },
        )
