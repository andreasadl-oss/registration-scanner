"""Per-record measures that Flags and the dataset both report."""

from __future__ import annotations

from dataclasses import dataclass

from .dates import Precision, difference, shared_precision
from .records import RegistryRecord

# Prospective registration became an ICMJE requirement in 2005.
MANDATE_YEAR = 2005


@dataclass(frozen=True)
class RegistrationTiming:
    """Registration date compared with start date at the precision both share."""

    precision: Precision  # the coarser precision of the two dates
    lag: int  # registration minus start, in units of `precision`; 0 is a tie

    @property
    def lag_days(self) -> int | None:
        return self.lag if self.precision is Precision.DAY else None

    @property
    def order(self) -> str:
        if self.lag > 0:
            return "after_start"
        if self.lag < 0:
            return "before_start"
        # A tie at day precision is the same day; at month or year precision it
        # is unknowable which came first.
        return "same_day" if self.precision is Precision.DAY else "order_undetermined"


def registration_timing(record: RegistryRecord) -> RegistrationTiming | None:
    reg, start = record.registration_date, record.start_date
    if reg is None or start is None:
        return None
    precision = shared_precision(reg, start)
    return RegistrationTiming(precision, difference(reg, start, precision))


def registration_lag_days(record: RegistryRecord) -> int | None:
    """Registration date minus start date, in days; only when both dates have day precision."""
    timing = registration_timing(record)
    return timing.lag_days if timing else None


def is_pre_mandate_study(record: RegistryRecord) -> bool | None:
    """Whether the start date falls before the ICMJE registration mandate (any precision)."""
    if record.start_date is None:
        return None
    return record.start_date.year < MANDATE_YEAR
