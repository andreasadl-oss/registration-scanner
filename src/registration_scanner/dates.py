"""Registry dates that keep their precision and their anticipated/actual type.

Registries publish dates at different precisions ("2018-03-20", "2018-03",
"2018") and mark start dates as anticipated or actual. A RegistryDate keeps
both facts so Flag rules can compare at the precision two dates share.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from enum import Enum


class Precision(Enum):
    DAY = "day"
    MONTH = "month"
    YEAR = "year"


class DateType(Enum):
    """Whether a registry says a date has happened or is planned."""

    ACTUAL = "actual"
    ANTICIPATED = "anticipated"


@dataclass(frozen=True)
class RegistryDate:
    year: int
    month: int | None
    day: int | None
    precision: Precision
    type: DateType | None = None

    def iso(self) -> str:
        if self.precision is Precision.DAY:
            return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"
        if self.precision is Precision.MONTH:
            return f"{self.year:04d}-{self.month:02d}"
        return f"{self.year:04d}"

    def as_date(self) -> dt.date:
        """The calendar date; only defined at day precision."""
        if self.precision is not Precision.DAY:
            raise ValueError(f"{self.iso()} has {self.precision.value} precision, not day")
        return dt.date(self.year, self.month, self.day)


_ISO_DAY = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def parse_iso(text: str | None, type: DateType | None = None) -> RegistryDate | None:
    """Parse an ISO date as published by a registry. Returns None if unparseable.

    Only day precision ("YYYY-MM-DD") is recognised so far.
    """
    if not text:
        return None
    m = _ISO_DAY.match(text.strip())
    if not m:
        return None
    year, month, day = (int(g) for g in m.groups())
    try:
        dt.date(year, month, day)
    except ValueError:
        return None
    return RegistryDate(year, month, day, Precision.DAY, type)
