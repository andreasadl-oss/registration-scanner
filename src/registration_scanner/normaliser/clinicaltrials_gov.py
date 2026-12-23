"""ClinicalTrials.gov API v2 study JSON -> RegistryRecord."""

from __future__ import annotations

from ..dates import DateType, RegistryDate, UnparsedDate, parse_iso
from ..records import RegistryRecord, SecondaryId, StartDate, StartDateBasis, StudyType

REGISTRY = "clinicaltrials_gov"

_DATE_TYPES = {"ACTUAL": DateType.ACTUAL, "ESTIMATED": DateType.ANTICIPATED}

_STUDY_TYPES = {
    "INTERVENTIONAL": StudyType.INTERVENTIONAL,
    "OBSERVATIONAL": StudyType.OBSERVATIONAL,
}


def normalise(payload: dict) -> RegistryRecord:
    protocol = payload.get("protocolSection", {})
    ident = protocol.get("identificationModule", {})
    status = protocol.get("statusModule", {})
    design = protocol.get("designModule", {})
    outcomes = protocol.get("outcomesModule")
    results_posted = payload.get("hasResults")

    start = status.get("startDateStruct") or {}
    raw_type = design.get("studyType")
    unparsed: list[UnparsedDate] = []
    start_date = _date("start_date", start.get("date"), _DATE_TYPES.get(start.get("type")), unparsed)

    return RegistryRecord(
        registry=REGISTRY,
        id=ident["nctId"],
        study_type=_STUDY_TYPES.get(raw_type, StudyType.OTHER) if raw_type else None,
        # First submission is the registration date (the WHO TRDS "date of registration").
        registration_date=_date(
            "registration_date", status.get("studyFirstSubmitDate"), DateType.ACTUAL, unparsed
        ),
        start_date=StartDate(start_date, StartDateBasis.START_DATE) if start_date else None,
        secondary_ids=tuple(
            SecondaryId(id=s["id"], type=s.get("type"))
            for s in ident.get("secondaryIdInfos", [])
            if s.get("id")
        ),
        url=f"https://clinicaltrials.gov/study/{ident['nctId']}",
        # No outcomesModule at all means the count is not reported, not zero.
        primary_outcome_count=len(outcomes.get("primaryOutcomes", [])) if outcomes else None,
        results_posted=results_posted,
        results_primary_outcome_count=_results_primary_count(payload) if results_posted else None,
        unparsed_dates=tuple(unparsed),
    )


def _date(
    field: str, text: str | None, type: DateType | None, unparsed: list[UnparsedDate]
) -> RegistryDate | None:
    """Parse a published date; keep the text in `unparsed` if it is not a readable date."""
    parsed = parse_iso(text, type)
    if parsed is None and text and text.strip():
        unparsed.append(UnparsedDate(field, text, type))
    return parsed


def _results_primary_count(payload: dict) -> int:
    measures = (
        payload.get("resultsSection", {})
        .get("outcomeMeasuresModule", {})
        .get("outcomeMeasures", [])
    )
    return sum(1 for m in measures if m.get("type") == "PRIMARY")
