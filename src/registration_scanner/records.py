"""Registry Records: one registry's entry for a Study, in a common shape."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .dates import RegistryDate, UnparsedDate


class StartDateBasis(Enum):
    """The published field(s) a start date was taken from, as the dataset states it."""

    # ClinicalTrials.gov `startDateStruct`.
    START_DATE = "start date"
    # EudraCT results: "Actual start date of recruitment" (ADR 0002).
    RECRUITMENT_START = "actual start date of recruitment (results)"
    # DRKS "Actual study start date" and "Planned study start date".
    DRKS_ACTUAL_START = "actual study start date"
    DRKS_PLANNED_START = "planned study start date"
    # ISRCTN `recruitmentStart`, published without saying whether it is planned or actual (ADR 0002).
    ISRCTN_RECRUITMENT_START = "recruitment start date (planned or actual not stated)"
    # CTIS `startDateEU`, by whether CTIS states that the trial runs in the EU/EEA only (ADR 0002).
    CTIS_START_EU_ONLY = "overall start date of the trial in the EU/EEA"
    CTIS_START_NOT_EU_ONLY = (
        "overall start date of the trial in the EU/EEA (trial not limited to the EU/EEA, or not stated)"
    )
    # CTIS `startDateEU` that looks reset in the transition from EudraCT (ADR 0002).
    CTIS_START_RESET = (
        "overall start date of the trial in the EU/EEA (on or after the CTIS decision, although the estimated "
        "start is earlier; possibly reset in the transition from EudraCT)"
    )
    # CTIS `estimatedRecruitmentStartDate`.
    CTIS_ESTIMATED_START = "estimated recruitment start date in the EU/EEA"
    # EudraCT authorisation stand-in: inferred, not published as a start (ADR 0002).
    AUTHORISATION_STAND_IN = (
        "competent authority decision or ethics committee opinion (later of the two), earliest country"
    )

    @property
    def is_inferred(self) -> bool:
        """Whether the date is inferred by the pipeline rather than published as a start date."""
        return self is StartDateBasis.AUTHORISATION_STAND_IN

    @property
    def may_be_planned(self) -> bool:
        """Whether the registry publishes the date as planned or actual without saying which."""
        return self is StartDateBasis.ISRCTN_RECRUITMENT_START

    @property
    def may_miss_earlier_start(self) -> bool:
        """Whether the Study may have started earlier, at sites this date does not cover or before
        its transition from EudraCT (ADR 0002)."""
        return self in (StartDateBasis.CTIS_START_NOT_EU_ONLY, StartDateBasis.CTIS_START_RESET)


@dataclass(frozen=True)
class StartDate:
    """A start date together with the published field(s) it was taken from."""

    date: RegistryDate  # carries precision and anticipated/actual type
    basis: StartDateBasis

    @property
    def is_inferred(self) -> bool:
        return self.basis.is_inferred

    def to_json(self) -> dict:
        """The date as the dataset publishes it, with its basis."""
        return {**self.date.to_json(), "basis": self.basis.value}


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
    start_date: StartDate | None  # the start date Flags use, with its basis
    secondary_ids: tuple[SecondaryId, ...] = field(default_factory=tuple)
    # A start date the pipeline infers rather than one the registry publishes (e.g. EudraCT's
    # authorisation stand-in), kept even when a published start is used instead.
    # It is never typed actual, so it never raises a Conflict Flag.
    inferred_start_date: StartDate | None = None
    url: str | None = None  # public page for the record, cited in Flags
    primary_outcome_count: int | None = None  # registered primary outcomes; None if not reported
    results_posted: bool | None = None  # None if the registry does not say
    results_primary_outcome_count: int | None = None  # None when no results are posted
    # Date fields published but not readable as a date (the parsed field is None).
    unparsed_dates: tuple[UnparsedDate, ...] = field(default_factory=tuple)

    @property
    def ref(self) -> dict:
        return {"registry": self.registry, "id": self.id}
