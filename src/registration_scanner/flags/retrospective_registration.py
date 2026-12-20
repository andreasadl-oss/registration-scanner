"""Retrospective Registration: Registration Lag > 0 days at the precision both dates share."""

from __future__ import annotations

from typing import Iterator

from ..measures import registration_lag_days
from .base import Flag, FlagContext

RULE = "retrospective_registration"


def rule(ctx: FlagContext) -> Iterator[Flag]:
    for record in ctx.records:
        lag = registration_lag_days(record)
        if lag is None or lag <= 0:
            continue
        start_type = record.start_date.type.value if record.start_date.type else None
        yield Flag(
            rule=RULE,
            records=(record,),
            values={
                "registration_date": record.registration_date.iso(),
                "start_date": record.start_date.iso(),
                "start_date_type": start_type,
                "study_type": record.study_type.value if record.study_type else None,
            },
            description=(
                f"Registration date {lag} days after "
                f"{start_type + ' ' if start_type else ''}start date"
            ),
            measures={"registration_lag_days": lag},
        )
