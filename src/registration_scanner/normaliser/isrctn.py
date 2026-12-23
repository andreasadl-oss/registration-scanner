"""ISRCTN registry record -> RegistryRecord.

An ISRCTN payload (see sources/isrctn.py) holds elements of the record's XML,
as the registry's API returns them:

    {"isrctn_id": "ISRCTN12345678", "xml": "<trial ...><isrctn dateAssigned=\"...\">12345678</isrctn> ...</trial>"}

An absent value is an empty element. Dates are UTC date-times
("2019-03-04T00:00:00.000Z"); only the date part is used.

Mapping:
- registration date: `dateAssigned`, when the ISRCTN was assigned.
- start date (ADR 0002): `recruitmentStart`. ISRCTN does not say whether it is
  planned or actual, so it has no type and never raises a Conflict Flag.
- secondary IDs: every `secondaryNumber`, with the registry's own `numberType`.
  They repeat `clinicalTrialsGovNumber` and `eudraCTNumber` (in all 240 live
  records checked on 2026-12-23). The type "ctis" also covers EudraCT numbers.
- study type: `primaryStudyDesign`: "Interventional", "Observational" or "Other".
- unparsed dates: either date above whose text is not a readable date, kept
  without its time.
- primary outcome counts: not reported, because ISRCTN publishes outcomes as
  one free text.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..dates import UnparsedDate, read_date
from ..records import RegistryRecord, SecondaryId, StartDate, StartDateBasis, StudyType

REGISTRY = "isrctn"
RECORD_URL = "https://www.isrctn.com/{}"

_STUDY_TYPES = {
    "Interventional": StudyType.INTERVENTIONAL,
    "Observational": StudyType.OBSERVATIONAL,
    "Other": StudyType.OTHER,
}
_TIME = re.compile(r"T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


def _day(published: str | None) -> str:
    """A date-time without its time."""
    return _TIME.sub("", (published or "").strip())


def normalise(payload: dict) -> RegistryRecord:
    trial = ET.fromstring(payload["xml"])
    unparsed: list[UnparsedDate] = []

    registered = read_date("registration_date", _day(trial.find("isrctn").get("dateAssigned")), None, unparsed)
    start = read_date("start_date", _day(trial.findtext("recruitmentStart")), None, unparsed)

    record_id = payload["isrctn_id"]
    return RegistryRecord(
        registry=REGISTRY,
        id=record_id,
        study_type=_STUDY_TYPES.get(trial.findtext("primaryStudyDesign")),
        registration_date=registered,
        start_date=StartDate(start, StartDateBasis.ISRCTN_RECRUITMENT_START) if start else None,
        secondary_ids=tuple(
            SecondaryId(number.text.strip(), number.get("numberType"))
            for number in trial.iterfind("externalRefs/secondaryNumbers/secondaryNumber")
            if number.text and number.text.strip()
        ),
        url=RECORD_URL.format(record_id),
        unparsed_dates=tuple(unparsed),
    )
