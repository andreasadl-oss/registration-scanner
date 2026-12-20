"""EU Clinical Trials Register (EudraCT) protocol texts -> RegistryRecord.

A EudraCT payload (see sources/eudract.py) holds the register's full-text
protocol download for each country of one EudraCT number:

    {"eudract_number": "2018-000412-31", "protocols": {"DE": "<text>", "FR": "<text>"}}

The text is parsed the way ctrdata's euctr2ndjson.js does it: a field starts on
a line like "A.5.2 <label>: <value>" or "N. <label>: <value>" (or one of the
summary header lines), and any other line continues the previous value.

Mapping (one record per EudraCT number, all countries combined):
- registration date: earliest "Date on which this record was first entered in
  the EudraCT database". This is the national authority's entry date, the
  closest analogue to a registration date the register publishes.
- start date: EUCTR protocols publish no start date. Following ctrdata's
  f.startDate, each country's start is the later of its competent authority
  decision and ethics committee opinion; the Study's start is the earliest
  country. It is a proxy (authorisation, not first enrolment), so it has no
  anticipated/actual type and `start_date_basis` says what it is.
- secondary IDs: A.5.2 (US NCT number) and A.5.1 (ISRCTN) from any country.
- study type: always interventional (EUCTR holds only interventional trials of
  medicinal products).
"""

from __future__ import annotations

import re

from ..dates import parse_iso
from ..records import RegistryRecord, SecondaryId, StudyType

REGISTRY = "eudract"
SEARCH_URL = "https://www.clinicaltrialsregister.eu/ctr-search/search?query={}"

START_DATE_BASIS = (
    "competent authority decision or ethics committee opinion (later of the two), earliest country"
)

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
_SEPARATORS = re.compile(r"[\u2028\u2029\t\r]")
_DMY = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")

ENTERED = "date_on_which_this_record_was_first_entered_in_the_eudract_database"
CA_DECISION = "n_date_of_competent_authority_decision"
EC_OPINION = "n_date_of_ethics_committee_opinion"
NCT_NUMBER = "a52_us_nct_clinicaltrialsgov_registry_number"
ISRCTN_NUMBER = "a51_isrctn_international_standard_randomised_controlled_trial_number"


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
        if value and value != _NOT_PRESENT:
            parsed.setdefault(key, value)
    return parsed


def _date(text: str | None):
    if text and (m := _DMY.match(text.strip())):
        text = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return parse_iso(text)


def _earliest(dates):
    dates = [d for d in dates if d is not None]
    return min(dates, key=lambda d: d.as_date()) if dates else None


def normalise(payload: dict) -> RegistryRecord:
    number = payload["eudract_number"]
    countries = [parse_protocol(text) for _, text in sorted(payload.get("protocols", {}).items())]

    country_starts = []
    for fields in countries:
        decisions = [d for d in (_date(fields.get(CA_DECISION)), _date(fields.get(EC_OPINION))) if d]
        if decisions:
            country_starts.append(max(decisions, key=lambda d: d.as_date()))

    secondary_ids: list[SecondaryId] = []
    for fields in countries:
        for key in (NCT_NUMBER, ISRCTN_NUMBER):
            if key in fields:
                sid = SecondaryId(id=fields[key], type=key)
                if sid not in secondary_ids:
                    secondary_ids.append(sid)

    start = _earliest(country_starts)
    return RegistryRecord(
        registry=REGISTRY,
        id=number,
        study_type=StudyType.INTERVENTIONAL,
        registration_date=_earliest(_date(f.get(ENTERED)) for f in countries),
        start_date=start,
        secondary_ids=tuple(secondary_ids),
        start_date_basis=START_DATE_BASIS if start else None,
        url=SEARCH_URL.format(number),
    )
