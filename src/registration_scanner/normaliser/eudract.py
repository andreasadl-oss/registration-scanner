"""EU Clinical Trials Register (EudraCT) protocol texts -> RegistryRecord.

A EudraCT payload (see sources/eudract.py) holds the register's full-text
protocol download for each country of one EudraCT number:

    {"eudract_number": "2018-000412-31", "protocols": {"DE": "<text>", "FR": "<text>"},
     "results": {"file": "EU-CTR 2018-000412-31 v2 - Results.xml",
                 "trialInformation": "<trialInformation>...</trialInformation>"}}

`results` is null when the register holds no results (HTTP 404), and absent in
payloads recorded before results were fetched; both mean "no results section".

The text is parsed the way ctrdata's euctr2ndjson.js does it: a field starts on
a line like "A.5.2 <label>: <value>" or "N. <label>: <value>" (or one of the
summary header lines), and any other line continues the previous value.

Mapping (one record per EudraCT number, all countries combined):
- registration date: earliest "Date on which this record was first entered in
  the EudraCT database". This is the national authority's entry date, the
  closest analogue to a registration date the register publishes.
- start date (ADR 0002): the results section's "Actual start date of
  recruitment" (`recruitmentStartDate`, published as local midnight such as
  "2019-06-06T00:00:00+02:00"; the date part is kept), typed actual. Results
  cover the whole trial, not only EU sites (see the spike report).
- inferred start date: EUCTR protocols publish no start date. Following
  ctrdata's f.startDate, each country's stand-in is the later of its competent
  authority decision and ethics committee opinion; the Study's is the earliest
  country. It is an authorisation date, not first enrolment, so it has no
  anticipated/actual type and never raises a Conflict Flag. It is always kept
  as the inferred start date, and is the start date (with its basis) when the
  results give no recruitment start.
- secondary IDs: A.5.2 (US NCT number) and A.5.1 (ISRCTN) from any country.
- study type: always interventional (EUCTR holds only interventional trials of
  medicinal products).
- unparsed dates: any of the four date fields above whose text is not a
  readable date, kept verbatim (once per distinct text) and left out of the
  dates derived from it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from ..dates import DateType, RegistryDate, UnparsedDate, parse_iso
from ..records import RegistryRecord, SecondaryId, StartDate, StartDateBasis, StudyType

REGISTRY = "eudract"
SEARCH_URL = "https://www.clinicaltrialsregister.eu/ctr-search/search?query={}"

STAND_IN_BASIS = StartDateBasis.AUTHORISATION_STAND_IN
RECRUITMENT_START_BASIS = StartDateBasis.RECRUITMENT_START

_HEADER_LABELS = (
    "EudraCT Number",
    "Sponsor's Protocol Code Number",
    "National Competent Authority",
    "Clinical Trial Type",
    "Trial Status",
    "Date on which this record was first entered in the EudraCT database",
    "Trial results",
    "Link",
)
_FIELD_START = re.compile(
    r"^(?:[ABDEFGHX]\.[1-9I]|[NP]\. |(?:" + "|".join(re.escape(h) for h in _HEADER_LABELS) + r"):)"
)
_FIELD = re.compile(r"^(.*?):\s*(.*)$")
_NOT_PRESENT = "Information not present in EudraCT"
_HAS_VALUE = re.compile(r"[A-Za-z0-9]")
_SEPARATORS = re.compile(r"[\u2028\u2029\t\r]")
_DMY = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
_RECRUITMENT_START = re.compile(r"<recruitmentStartDate>([^<]*)</recruitmentStartDate>")
_LOCAL_MIDNIGHT = re.compile(r"^(\d{4}-\d{2}-\d{2})T00:00:00(?:[+-]\d{2}:\d{2}|Z)?$")

ENTERED = "date_on_which_this_record_was_first_entered_in_the_eudract_database"
CA_DECISION = "n_date_of_competent_authority_decision"
EC_OPINION = "n_date_of_ethics_committee_opinion"
NCT_NUMBER = "a52_us_nct_clinicaltrialsgov_registry_number"
ISRCTN_NUMBER = "a51_isrctn_international_standard_randomised_controlled_trial_number"

# The field name each published date is reported under when it cannot be read.
_DATE_FIELDS = {
    ENTERED: "registration_date",
    CA_DECISION: "competent_authority_decision_date",
    EC_OPINION: "ethics_committee_opinion_date",
}
RECRUITMENT_START_FIELD = "recruitment_start_date"


def _key(label: str) -> str:
    """ctrdata's key normalisation: lower case, spaces to '_', drop anything else."""
    return re.sub(r"[^a-z0-9_]", "", label.strip().lower().replace(" ", "_"))


def parse_protocol(text: str) -> dict[str, str]:
    """Fields of one country's protocol text, keyed as ctrdata keys them (first value wins)."""
    fields: list[list[str]] = []
    for line in _SEPARATORS.sub(" ", text).split("\n"):
        line = line.strip()
        if not line:
            continue
        if _FIELD_START.match(line) or not fields:
            fields.append([line])
        else:
            fields[-1].append(line)
    parsed: dict[str, str] = {}
    for parts in fields:
        m = _FIELD.match(" ".join(parts))
        if not m:
            continue
        key, value = _key(m.group(1)), m.group(2).strip()
        # "---" (seen live in A.5.1) and similar placeholders carry no value.
        if _HAS_VALUE.search(value) and value != _NOT_PRESENT:
            parsed.setdefault(key, value)
    return parsed


def protocol_fields(payload: dict) -> list[dict[str, str]]:
    """Each country's parsed protocol fields, in country-code order."""
    return [parse_protocol(text) for _, text in sorted(payload.get("protocols", {}).items())]


def _date(fields: dict[str, str], key: str, unparsed: list[UnparsedDate]) -> RegistryDate | None:
    """Parse a published date; keep the text in `unparsed` if it is not a readable date."""
    text = fields.get(key)
    if not text:
        return None
    iso = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if (m := _DMY.match(text.strip())) else text
    parsed = parse_iso(iso)
    if parsed is None:
        entry = UnparsedDate(_DATE_FIELDS[key], text)
        if entry not in unparsed:
            unparsed.append(entry)
    return parsed


class StandInSource(Enum):
    """Which published date supplied the authorisation stand-in in its earliest country."""

    CA_DECISION = "CA decision"
    EC_OPINION = "EC opinion"
    SAME_DAY = "CA decision = EC opinion"


@dataclass(frozen=True)
class StandIn:
    """The authorisation stand-in for a start date, and the published date that supplied it."""

    date: RegistryDate
    source: StandInSource


def authorisation_stand_in(
    countries: list[dict[str, str]], unparsed: list[UnparsedDate] | None = None
) -> StandIn | None:
    """Per country the later of CA decision and EC opinion; then the earliest country.

    Unreadable dates are added to `unparsed` when given. None when no country
    publishes either date (e.g. third-country-only records, which have no section N).
    """
    unparsed = [] if unparsed is None else unparsed
    best: StandIn | None = None
    for fields in countries:
        ca, ec = _date(fields, CA_DECISION, unparsed), _date(fields, EC_OPINION, unparsed)
        if ca and ec:
            if ca.as_date() == ec.as_date():
                country = StandIn(ca, StandInSource.SAME_DAY)
            elif ca.as_date() > ec.as_date():
                country = StandIn(ca, StandInSource.CA_DECISION)
            else:
                country = StandIn(ec, StandInSource.EC_OPINION)
        elif ca or ec:
            country = StandIn(ca, StandInSource.CA_DECISION) if ca else StandIn(ec, StandInSource.EC_OPINION)
        else:
            continue
        if best is None or country.date.as_date() < best.date.as_date():
            best = country
    return best


def _recruitment_start(payload: dict, unparsed: list[UnparsedDate]) -> RegistryDate | None:
    """The results section's actual start date of recruitment, if published."""
    results = payload.get("results") or {}
    m = _RECRUITMENT_START.search(results.get("trialInformation") or "")
    if not m:
        return None
    text = m.group(1)
    day = _LOCAL_MIDNIGHT.match(text.strip())
    parsed = parse_iso(day.group(1), DateType.ACTUAL) if day else None
    if parsed is None:
        unparsed.append(UnparsedDate(RECRUITMENT_START_FIELD, text, DateType.ACTUAL))
    return parsed


def _earliest(dates):
    dates = [d for d in dates if d is not None]
    return min(dates, key=lambda d: d.as_date()) if dates else None


def normalise(payload: dict) -> RegistryRecord:
    number = payload["eudract_number"]
    countries = protocol_fields(payload)
    unparsed: list[UnparsedDate] = []

    entered = [_date(fields, ENTERED, unparsed) for fields in countries]
    found = authorisation_stand_in(countries, unparsed)
    stand_in = StartDate(found.date, STAND_IN_BASIS) if found else None

    secondary_ids: list[SecondaryId] = []
    for fields in countries:
        for key in (NCT_NUMBER, ISRCTN_NUMBER):
            if key in fields:
                sid = SecondaryId(id=fields[key], type=key)
                if sid not in secondary_ids:
                    secondary_ids.append(sid)

    recruitment = _recruitment_start(payload, unparsed)
    start = StartDate(recruitment, RECRUITMENT_START_BASIS) if recruitment else stand_in
    return RegistryRecord(
        registry=REGISTRY,
        id=number,
        study_type=StudyType.INTERVENTIONAL,
        registration_date=_earliest(entered),
        start_date=start,
        secondary_ids=tuple(secondary_ids),
        inferred_start_date=stand_in,
        url=SEARCH_URL.format(number),
        unparsed_dates=tuple(unparsed),
    )
