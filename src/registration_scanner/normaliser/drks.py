"""German Clinical Trials Register (DRKS) record page -> RegistryRecord.

A DRKS payload (see sources/drks.py) holds sections of the English record page,
as the register marks them up:

    {"drks_id": "DRKS00000001", "html": "<h3>Organizational Data</h3> ... <dt>label:</dt> <dd>value</dd> ..."}

Every field is a `<dt>` label with a `<dd>` value; an empty field is published
as "No Entry". Dates are ISO ("2019-03-04").

Mapping:
- registration date: "Date of registration in DRKS". A Study registered in
  another registry first keeps that earlier date only in the other registry.
- start date (ADR 0002): "Actual study start date", typed actual; without a
  readable one, "Planned study start date", typed anticipated.
- secondary IDs: every "Further identification numbers" field.
- study type: "Interventional", or "Non-interventional" (observational).
- unparsed dates: any of the three dates above whose text is not a readable
  date, kept verbatim.
- primary outcome counts: not reported, because DRKS publishes outcomes as one
  free text.
"""

from __future__ import annotations

import html
import re

from ..dates import DateType, RegistryDate, UnparsedDate, parse_iso
from ..records import RegistryRecord, SecondaryId, StartDate, StartDateBasis, StudyType

REGISTRY = "drks"
RECORD_URL = "https://drks.de/search/en/trial/{}"

REGISTERED = "Date of registration in DRKS"
ACTUAL_START = "Actual study start date"
PLANNED_START = "Planned study start date"
STUDY_TYPE = "Study type"
ID_FIELDS = (
    "Other WHO Primary Registry or Data Provider ID",
    "EudraCT Number",
    "Other secondary IDs",
    "UTN (Universal Trial Number)",
    "EUDAMED Number",
)

_NO_ENTRY = "No Entry"
_STUDY_TYPES = {
    "Interventional": StudyType.INTERVENTIONAL,
    "Non-interventional": StudyType.OBSERVATIONAL,
}
_FIELD = re.compile(r"<dt\b[^>]*>([^<]*)</dt>\s*<dd\b[^>]*>(.*?)</dd>", re.DOTALL)
_TAG = re.compile(r"<[^>]*>")


def _text(markup: str) -> str:
    return " ".join(html.unescape(_TAG.sub(" ", markup)).split())


def parse_fields(markup: str) -> dict[str, str]:
    """The page's fields by label, without "No Entry" fields (first value wins)."""
    fields: dict[str, str] = {}
    for label, value in _FIELD.findall(markup):
        value = _text(value)
        if value and value != _NO_ENTRY:
            fields.setdefault(_text(label).removesuffix(":"), value)
    return fields


def normalise(payload: dict) -> RegistryRecord:
    fields = parse_fields(payload["html"])
    unparsed: list[UnparsedDate] = []

    def date(label: str, name: str, type: DateType | None = None) -> RegistryDate | None:
        text = fields.get(label)
        parsed = parse_iso(text, type)
        if text and parsed is None:
            unparsed.append(UnparsedDate(name, text, type))
        return parsed

    registered = date(REGISTERED, "registration_date")
    actual = date(ACTUAL_START, "start_date", DateType.ACTUAL)
    planned = date(PLANNED_START, "start_date", DateType.ANTICIPATED)
    start = None
    if actual:
        start = StartDate(actual, StartDateBasis.DRKS_ACTUAL_START)
    elif planned:
        start = StartDate(planned, StartDateBasis.DRKS_PLANNED_START)

    record_id = payload["drks_id"]
    return RegistryRecord(
        registry=REGISTRY,
        id=record_id,
        study_type=_STUDY_TYPES.get(fields.get(STUDY_TYPE)),
        registration_date=registered,
        start_date=start,
        secondary_ids=tuple(SecondaryId(fields[label], label) for label in ID_FIELDS if label in fields),
        url=RECORD_URL.format(record_id),
        unparsed_dates=tuple(unparsed),
    )
