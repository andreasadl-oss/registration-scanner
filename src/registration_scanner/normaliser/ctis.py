"""EU Clinical Trials Information System (CTIS) record -> RegistryRecord.

A CTIS payload (see sources/ctis.py) is the public API's JSON for one record,
reduced to the fields read here. Dates are ISO ("2024-09-10"); a value the
record does not have is an absent key.

Mapping:
- registration date: `submissionDate` of the INITIAL application, which CTIS
  shows as "First submitted". It is the counterpart of ClinicalTrials.gov's
  first submission. A trial transitioned from EudraCT has none: its date here is
  the day of the transition, not of its first registration (ADR 0002). Its
  EudraCT record keeps its own.
- start date (ADR 0002): `startDateEU`, "Overall start date of the trial (in
  the EU)", typed actual. Its basis says whether CTIS states that the trial
  runs in the EU/EEA only; without that statement the start is not comparable
  with another registry's. Nor is the start of a transitioned trial that is on
  or after the CTIS decision (`decisionDate` of the INITIAL application) while
  the estimated start is earlier: it looks reset in the transition, and its basis
  says so. With no readable EU start,
  `estimatedRecruitmentStartDate`, typed anticipated.
- EU/EEA only: `trialRegion` is "EEA" (CTIS: "EEA only"; the other values are
  "NonEEA" and "Both") and no country outside the EEA (`rowCountriesInfo`) is
  listed. Anything else, a missing region included, is not EU/EEA only.
- secondary IDs: the EudraCT number the trial was transitioned from
  (`eudraCt.eudraCtCode`), and every `secondaryIdentifyingNumbers` entry.
- study type: always interventional (CTIS holds only clinical trials of
  medicinal products).
- unparsed dates: any registration or start date above whose text is not a readable
  date, kept verbatim.
- primary outcome counts: not read, because CTIS publishes results as
  documents, so there is no results count to compare with.
"""

from __future__ import annotations

from ..dates import DateType, RegistryDate, UnparsedDate, difference, parse_iso, read_date, shared_precision
from ..records import RegistryRecord, SecondaryId, StartDate, StartDateBasis, StudyType

REGISTRY = "ctis"
RECORD_URL = "https://euclinicaltrials.eu/ctis-public/view/{}"

_EEA_ONLY = "EEA"
_INITIAL = "INITIAL"
EUDRACT_CODE = "eudraCtCode"  # also the type of the secondary ID made from it


def _secondary_ids(eudract: dict, numbers: dict) -> tuple[SecondaryId, ...]:
    ids = [SecondaryId(eudract[EUDRACT_CODE], EUDRACT_CODE)] if eudract.get(EUDRACT_CODE) else []
    for key, value in sorted(numbers.items()):
        # `additionalRegistries` is a list of named registries; every other key is one number.
        for entry in value if isinstance(value, list) else [value]:
            if entry and entry.get("number"):
                ids.append(SecondaryId(entry["number"], entry.get("otherRegistryName") or key))
    return tuple(ids)


def _looks_reset(start: RegistryDate, estimated: RegistryDate | None, decision: RegistryDate | None) -> bool:
    """Whether a transitioned trial's EU start is on or after the CTIS decision but its estimated start is earlier."""
    if estimated is None or decision is None:
        return False
    return (
        difference(start, decision, shared_precision(start, decision)) >= 0
        and difference(start, estimated, shared_precision(start, estimated)) > 0
    )


def normalise(payload: dict) -> RegistryRecord:
    application = payload.get("authorizedApplication") or {}
    part_one = application.get("authorizedPartI") or {}
    details = part_one.get("trialDetails") or {}
    duration = (details.get("trialInformation") or {}).get("trialDuration") or {}
    identifiers = details.get("clinicalTrialIdentifiers") or {}
    unparsed: list[UnparsedDate] = []

    initial = next((a for a in application.get("applicationInfo") or () if a.get("type") == _INITIAL), {})
    eudract = application.get("eudraCt") or {}
    transitioned = bool(eudract.get("isTransitioned"))
    registered = (
        None if transitioned else read_date("registration_date", initial.get("submissionDate"), None, unparsed)
    )
    eu_start = read_date("start_date", payload.get("startDateEU"), DateType.ACTUAL, unparsed)
    estimated = read_date(
        "start_date", duration.get("estimatedRecruitmentStartDate"), DateType.ANTICIPATED, unparsed
    )
    start = None
    if eu_start:
        if transitioned and _looks_reset(eu_start, estimated, parse_iso(initial.get("decisionDate"))):
            basis = StartDateBasis.CTIS_START_RESET
        elif payload.get("trialRegion") == _EEA_ONLY and not part_one.get("rowCountriesInfo"):
            basis = StartDateBasis.CTIS_START_EU_ONLY
        else:
            basis = StartDateBasis.CTIS_START_NOT_EU_ONLY
        start = StartDate(eu_start, basis)
    elif estimated:
        start = StartDate(estimated, StartDateBasis.CTIS_ESTIMATED_START)

    record_id = payload["ctNumber"]
    return RegistryRecord(
        registry=REGISTRY,
        id=record_id,
        study_type=StudyType.INTERVENTIONAL,
        registration_date=registered,
        start_date=start,
        secondary_ids=_secondary_ids(eudract, identifiers.get("secondaryIdentifyingNumbers") or {}),
        url=RECORD_URL.format(record_id),
        unparsed_dates=tuple(unparsed),
    )
