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


_ISO = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def parse_iso(text: str | None, type: DateType | None = None) -> RegistryDate | None:
    """Parse an ISO date as published by a registry. Returns None if unparseable.

    "YYYY-MM-DD", "YYYY-MM" and "YYYY" are recognised, at day, month and year
    precision. Missing parts are never imputed.
    """
    if not text:
        return None
    m = _ISO.match(text.strip())
    if not m:
        return None
    year, month, day = (int(g) if g else None for g in m.groups())
    try:
        dt.date(year, month or 1, day or 1)
    except ValueError:
        return None
    if day is not None:
        return RegistryDate(year, month, day, Precision.DAY, type)
    if month is not None:
        return RegistryDate(year, month, None, Precision.MONTH, type)
    return RegistryDate(year, None, None, Precision.YEAR, type)


@dataclass(frozen=True)
class UnparsedDate:
    """A date field whose published text could not be read as a date, kept verbatim."""

    field: str  # e.g. "start_date"
    published: str  # the text exactly as the registry published it
    type: DateType | None = None


_DAY_MONTH = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{2}|\d{4})$")


def is_ambiguous_day_month(text: str) -> bool:
    """Whether `text` reads as a valid date with day and month either way round.

    "03/04/2018" is 3 April or 4 March. "25/04/2018" and "05/05/2018" are not
    ambiguous: only one order is a date, or both orders give the same date.
    """
    m = _DAY_MONTH.match(text.strip())
    if not m:
        return False
    a, b = int(m.group(1)), int(m.group(2))
    return a != b and 1 <= a <= 12 and 1 <= b <= 12


_COARSENESS = {Precision.DAY: 0, Precision.MONTH: 1, Precision.YEAR: 2}


def shared_precision(a: RegistryDate, b: RegistryDate) -> Precision:
    """The coarser precision of the two dates: the finest at which both are known."""
    return max(a.precision, b.precision, key=_COARSENESS.__getitem__)


def difference(later: RegistryDate, earlier: RegistryDate, precision: Precision) -> int:
    """`later - earlier` in whole units of `precision` (days, calendar months or years).

    Both dates are truncated to `precision` first, so 0 means they fall in the
    same day, month or year.
    """
    if precision is Precision.DAY:
        return (later.as_date() - earlier.as_date()).days
    if precision is Precision.MONTH:
        return (later.year * 12 + later.month) - (earlier.year * 12 + earlier.month)
    return later.year - earlier.year
