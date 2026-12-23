"""Flag and rule types shared by every Flag rule."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Callable, Iterable

from ..linker import Link
from ..records import RegistryRecord


@dataclass(frozen=True)
class Flag:
    rule: str  # the rule that produced it, e.g. "retrospective_registration"
    records: tuple[RegistryRecord, ...]  # one record, or two for Conflict Flags
    values: dict  # the field values the rule used, as published (ISO strings etc.)
    description: str  # what the record says, never what anyone did
    measures: dict = field(default_factory=dict)  # sortable numbers, e.g. registration_lag_days

    def to_json(self) -> dict:
        return {
            "rule": self.rule,
            "records": [r.ref for r in self.records],
            "values": self.values,
            "description": self.description,
            **self.measures,
        }


@dataclass(frozen=True)
class FlagContext:
    records: list[RegistryRecord]
    links: list[Link]
    snapshot_date: dt.date


# Ends the description of a Flag that rests on a start date the pipeline infers.
INFERRED_START_CAVEAT = (
    ". Caveat: this start date is inferred from authorisation dates, not published as a "
    "start date, and is unreliable"
)


Rule = Callable[[FlagContext], Iterable[Flag]]
