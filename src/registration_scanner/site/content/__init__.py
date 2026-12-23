"""Content the site shows that people write by hand, in the JSON files beside this module.

hand_checks.json, at most one entry per rule:

    {"hand_checks": [{
        "rule": "retrospective_registration",   a rule in wording.RULES
        "date": "YYYY-MM-DD",                   when the check was finished
        "sample": "...",                        where to find the sample: a URL, or text
        "sample_size": 0,                       records checked, at least 1
        "real_anomaly": 0, "data_error": 0, "cannot_tell": 0    add up to sample_size
    }]}

An entry in the file is published on the methods page, so add one only for a finished check.

corrections.json, in any order (the page shows the newest first):

    {"corrections": [{
        "date": "YYYY-MM-DD",                   when it was corrected
        "records": [{"registry": "clinicaltrials_gov", "id": "NCT..."}],    [] if not about a record
        "correction": "...",                    what the site said and what it says now
        "report": "https://github.com/..."      the issue that reported it, or null
    }]}

Everything here is public: name no reporter and include no personal or patient data.
The files are checked on load: anything missing, unknown or inconsistent is a ValueError.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, fields
from pathlib import Path

from .. import wording

HAND_CHECKS_FILE = Path(__file__).parent / "hand_checks.json"
CORRECTIONS_FILE = Path(__file__).parent / "corrections.json"


@dataclass(frozen=True)
class HandCheck:
    rule: str
    date: str
    sample: str
    sample_size: int
    real_anomaly: int
    data_error: int
    cannot_tell: int

    def __post_init__(self):
        if self.rule not in wording.RULES:
            raise ValueError(f"unknown rule {self.rule!r}")
        _check_date(self.date)
        _check_text("sample", self.sample)
        for name in ("sample_size", "real_anomaly", "data_error", "cannot_tell"):
            count = getattr(self, name)
            if type(count) is not int or count < (name == "sample_size"):
                raise ValueError(f"{name} is {count!r}, not a possible count")
        if self.real_anomaly + self.data_error + self.cannot_tell != self.sample_size:
            raise ValueError("real_anomaly, data_error and cannot_tell do not add up to sample_size")


@dataclass(frozen=True)
class Correction:
    date: str
    records: list[dict]
    correction: str
    report: str | None

    def __post_init__(self):
        _check_date(self.date)
        _check_text("correction", self.correction)
        if not isinstance(self.records, list):
            raise ValueError("records is not a list")
        for ref in self.records:
            if not isinstance(ref, dict) or set(ref) != {"registry", "id"}:
                raise ValueError(f"record {ref!r} is not a registry and an id")
            _check_text("registry", ref["registry"])
            _check_text("id", ref["id"])
        if self.report is not None and not str(self.report).startswith("https://"):
            raise ValueError(f"report {self.report!r} is not an https link")


def _check_date(value) -> None:
    try:
        valid = dt.date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise ValueError(f"date {value!r} is not a YYYY-MM-DD date")


def _check_text(name: str, value) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} is empty or not text")


def _load(path: Path | str, key: str, entry_type: type) -> list:
    """The entries of `{key: [...]}` as `entry_type`; errors name the file and the entry."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {key} or not isinstance(data[key], list):
        raise ValueError(f'{path}: expected {{"{key}": [...]}}')
    expected = {f.name for f in fields(entry_type)}
    entries = []
    for n, entry in enumerate(data[key], start=1):
        try:
            if not isinstance(entry, dict):
                raise ValueError("not an object")
            if wrong := expected ^ set(entry):
                raise ValueError(f"missing or unknown fields: {', '.join(sorted(wrong))}")
            entries.append(entry_type(**entry))
        except ValueError as error:
            raise ValueError(f"{path}, {key} entry {n}: {error}") from error
    return entries


def load_hand_checks(path: Path | str = HAND_CHECKS_FILE) -> dict[str, HandCheck]:
    """The published hand-checks by rule."""
    checks: dict[str, HandCheck] = {}
    for check in _load(path, "hand_checks", HandCheck):
        if check.rule in checks:
            raise ValueError(f"{path}: {check.rule} is listed twice")
        checks[check.rule] = check
    return checks


def published_rules(path: Path | str = HAND_CHECKS_FILE) -> list[str]:
    """The rules with a published hand-check, in the order the site lists rules."""
    checks = load_hand_checks(path)
    return [rule for rule in wording.RULES if rule in checks]


def load_corrections(path: Path | str = CORRECTIONS_FILE) -> list[Correction]:
    """The accepted corrections, newest first."""
    return sorted(_load(path, "corrections", Correction), key=lambda c: c.date, reverse=True)
