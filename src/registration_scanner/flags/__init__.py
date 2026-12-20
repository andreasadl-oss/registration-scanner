"""Flag engine: pure rules over normalised records and Links.

Add a rule by writing a module with `RULE` (its name) and `rule(ctx)`, then
listing it in RULES.
"""

from __future__ import annotations

from . import (
    implausible_value,
    primary_outcome_count_mismatch,
    retrospective_registration,
    start_date_conflict,
)
from .base import Flag, FlagContext, Rule

RULES: list[Rule] = [
    retrospective_registration.rule,
    start_date_conflict.rule,
    primary_outcome_count_mismatch.rule,
    implausible_value.rule,
]


def evaluate(ctx: FlagContext) -> list[Flag]:
    return [flag for rule in RULES for flag in rule(ctx)]


__all__ = ["Flag", "FlagContext", "RULES", "Rule", "evaluate"]
