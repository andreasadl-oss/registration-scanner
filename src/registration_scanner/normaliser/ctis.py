"""EU Clinical Trials Information System (CTIS) record -> RegistryRecord.

A CTIS payload (see sources/ctis.py) is the public API's JSON for one trial,
reduced to the fields read here. Dates are ISO ("2024-09-10"); a value the
trial does not have is an absent key.

Mapping:
- registration date: `submissionDate` of the INITIAL application, which CTIS
  shows as "First submitted". It is the counterpart of ClinicalTrials.gov's
  first submission. For a trial transitioned from EudraCT it is the day of the
  transition, so it can fall years after the trial started (ADR 0002).
- start date (ADR 0002): `startDateEU`, "Overall start date of the trial (in
  the EU)", typed actual. Its basis says whether CTIS states that the trial
  runs in the EU/EEA only; without that statement the start is not comparable
  with another registry's. With no readable EU start,
  `estimatedRecruitmentStartDate`, typed anticipated.
- EU/EEA only: `trialRegion` is "EEA" (CTIS: "EEA only"; the other values are
  "NonEEA" and "Both") and no country outside the EEA (`rowCountriesInfo`) is
  listed. Anything else, a missing region included, is not EU/EEA only.
- secondary IDs: the EudraCT number the trial was transitioned from
  (`eudraCt.eudraCtCode`), and every `secondaryIdentifyingNumbers` entry.
- study type: always interventional (CTIS holds only clinical trials of
  medicinal products).
- unparsed dates: any of the three dates above whose text is not a readable
  date, kept verbatim.
- primary outcome counts: not read, because CTIS publishes results as
  documents, so there is no results count to compare with.
"""

from __future__ import annotations

from ..dates import DateType, RegistryDate, UnparsedDate, parse_iso
from ..records import RegistryRecord, SecondaryId, StartDate, StartDateBasis, StudyType

REGISTRY = "ctis"
RECORD_URL = "https://euclinicaltrials.eu/ctis-public/view/{}"

_EEA_ONLY = "EEA"
_INITIAL = "INITIAL"
_EUDRACT_CODE = "eudraCtCode"


def _secondary_ids(eudract: dict, numbers: dict) -> tuple[SecondaryId, ...]:
    ids = [SecondaryId(eudract[_EUDRACT_CODE], _EUDRACT_CODE)] if eudract.get(_EUDRACT_CODE) else []
    for key, value in sorted(numbers.items()):
        # `additionalRegistries` is a list of named registries; every other key is one number.
        for entry in value if isinstance(value, list) else [value]:
            if entry and entry.get("number"):
                ids.append(SecondaryId(entry["number"], entry.get("otherRegistryName") or key))
    return tuple(ids)


def normalise(payload: dict) -> RegistryRecord:
    application = payload.get("authorizedApplication") or {}
    part_one = application.get("authorizedPartI") or {}
    details = part_one.get("trialDetails") or {}
    duration = (details.get("trialInformation") or {}).get("trialDuration") or {}
    identifiers = details.get("clinicalTrialIdentifiers") or {}
    unparsed: list[UnparsedDate] = []

    def date(text: str | None, name: str, type: DateType | None = None) -> RegistryDate | None:
        parsed = parse_iso(text, type)
        if text and parsed is None:
            unparsed.append(UnparsedDate(name, text, type))
        return parsed

    submitted = next(
        (a.get("submissionDate") for a in application.get("applicationInfo") or () if a.get("type") == _INITIAL),
        None,
    )
    registered = date(submitted, "registration_date")
    eu_start = date(payload.get("startDateEU"), "start_date", DateType.ACTUAL)
    estimated = date(duration.get("estimatedRecruitmentStartDate"), "start_date", DateType.ANTICIPATED)
    start = None
    if eu_start:
        eu_only = payload.get("trialRegion") == _EEA_ONLY and not part_one.get("rowCountriesInfo")
        start = StartDate(
            eu_start, StartDateBasis.CTIS_START_EU_ONLY if eu_only else StartDateBasis.CTIS_START_NOT_EU_ONLY
        )
    elif estimated:
        start = StartDate(estimated, StartDateBasis.CTIS_ESTIMATED_START)

    record_id = payload["ctNumber"]
    return RegistryRecord(
        registry=REGISTRY,
        id=record_id,
        study_type=StudyType.INTERVENTIONAL,
        registration_date=registered,
        start_date=start,
        secondary_ids=_secondary_ids(
            application.get("eudraCt") or {}, identifiers.get("secondaryIdentifyingNumbers") or {}
        ),
        url=RECORD_URL.format(record_id),
        unparsed_dates=tuple(unparsed),
    )
