"""Per-record measures that Flags and the dataset both report."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .dates import Precision, difference, shared_precision
from .records import RegistryRecord

# Prospective registration became an ICMJE requirement in 2005.
MANDATE_YEAR = 2005


class RegistrationOrder(Enum):
    """Which came first, registration or start, at the precision both dates share."""

    BEFORE_START = "before_start"
    SAME_DAY = "same_day"
    AFTER_START = "after_start"
    # Same month or year at the shared precision: unknowable which came first.
    ORDER_UNDETERMINED = "order_undetermined"


@dataclass(frozen=True)
class RegistrationTiming:
    """Registration date compared with start date at the precision both share."""

    precision: Precision  # the coarser precision of the two dates
    lag: int  # registration minus start, in units of `precision`; 0 is a tie
    # The smallest lag in days the published dates allow, each date over its own range.
    # Equal to `lag` at day precision, and above 0 exactly when `lag` is.
    lag_min_days: int

    @property
    def lag_days(self) -> int | None:
        return self.lag if self.precision is Precision.DAY else None

    @property
    def order(self) -> RegistrationOrder:
        if self.lag > 0:
            return RegistrationOrder.AFTER_START
        if self.lag < 0:
            return RegistrationOrder.BEFORE_START
        # A tie at day precision is the same day; at month or year precision it
        # is unknowable which came first.
        if self.precision is Precision.DAY:
            return RegistrationOrder.SAME_DAY
        return RegistrationOrder.ORDER_UNDETERMINED


def registration_timing(record: RegistryRecord) -> RegistrationTiming | None:
    if record.registration_date is None or record.start_date is None:
        return None
    reg, start = record.registration_date, record.start_date.date
    precision = shared_precision(reg, start)
    return RegistrationTiming(
        precision=precision,
        lag=difference(reg, start, precision),
        lag_min_days=(reg.earliest() - start.latest()).days,
    )


def is_pre_mandate_study(record: RegistryRecord) -> bool | None:
    """Whether the start date falls before the ICMJE registration mandate (any precision)."""
    if record.start_date is None:
        return None
    return record.start_date.date.year < MANDATE_YEAR
