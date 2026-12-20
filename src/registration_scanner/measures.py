"""Per-record measures that Flags and the dataset both report."""

from __future__ import annotations

from .dates import Precision
from .records import RegistryRecord


def registration_lag_days(record: RegistryRecord) -> int | None:
    """Registration date minus start date, in days; negative if registered before start.

    Only defined when both dates have day precision.
    """
    reg, start = record.registration_date, record.start_date
    if reg is None or start is None:
        return None
    if reg.precision is not Precision.DAY or start.precision is not Precision.DAY:
        return None
    return (reg.as_date() - start.as_date()).days
