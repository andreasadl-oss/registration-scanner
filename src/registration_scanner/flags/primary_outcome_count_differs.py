"""Primary-outcome-count indicator: registered primary outcomes vs primary outcomes in posted results.

Applies only to records with posted results. A difference is a reason to run a proper
outcome-switching check, not evidence of one.
"""

from __future__ import annotations

from typing import Iterator

from .base import Flag, FlagContext

RULE = "primary_outcome_count_differs"


def _outcomes(count: int) -> str:
    return f"{count} primary outcome{'' if count == 1 else 's'}"


def rule(ctx: FlagContext) -> Iterator[Flag]:
    for record in ctx.records:
        registered = record.primary_outcome_count
        in_results = record.results_primary_outcome_count
        if not record.results_posted or registered is None or in_results is None:
            continue
        if registered == in_results:
            continue
        yield Flag(
            rule=RULE,
            records=(record,),
            values={
                "primary_outcome_count": registered,
                "results_primary_outcome_count": in_results,
            },
            description=(
                f"{_outcomes(registered)} registered, {_outcomes(in_results)} in posted results"
            ),
        )
