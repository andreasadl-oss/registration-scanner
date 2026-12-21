"""Registry Records: one registry's entry for a Study, in a common shape."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .dates import RegistryDate, UnparsedDate


class StudyType(Enum):
    INTERVENTIONAL = "interventional"
    OBSERVATIONAL = "observational"
    OTHER = "other"


@dataclass(frozen=True)
class SecondaryId:
    """An identifier a record lists for the same Study (possibly in another registry)."""

    id: str
    type: str | None = None  # registry's own label, e.g. "EUDRACT_NUMBER"


@dataclass(frozen=True)
class RegistryRecord:
    registry: str  # source name, e.g. "clinicaltrials_gov"
    id: str  # that registry's ID, e.g. "NCT03456789"
    study_type: StudyType | None
    registration_date: RegistryDate | None
    start_date: RegistryDate | None  # carries anticipated/actual type
    secondary_ids: tuple[SecondaryId, ...] = field(default_factory=tuple)
    # Which published field(s) the start date was taken from, e.g. "start date" or a proxy.
    start_date_basis: str | None = None
    # A start date the pipeline infers rather than one the registry publishes (e.g. EudraCT's
    # authorisation stand-in), kept with its basis even when a published start is used instead.
    # It is never typed actual, so it never raises a Conflict Flag.
    inferred_start_date: RegistryDate | None = None
    inferred_start_date_basis: str | None = None
    url: str | None = None  # public page for the record, cited in Flags
    primary_outcome_count: int | None = None  # registered primary outcomes; None if not reported
    results_posted: bool | None = None  # None if the registry does not say
    results_primary_outcome_count: int | None = None  # None when no results are posted
    # Date fields published but not readable as a date (the parsed field is None).
    unparsed_dates: tuple[UnparsedDate, ...] = field(default_factory=tuple)

    @property
    def ref(self) -> dict:
        return {"registry": self.registry, "id": self.id}
