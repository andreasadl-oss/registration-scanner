"""Names and texts the site shows for rules, fields and registries.

Wording describes the record, never people. See GLOSSARY.md for the terms.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..flags import (
    implausible_value,
    primary_outcome_count_differs,
    retrospective_registration,
    start_date_conflict,
)
from ..records import StartDateBasis
from ..registries import registry_name

NOTICE = (
    "A Flag is a reason to check, not proof. It describes what a Registry Record says as "
    "published; it is not an allegation about a study or the people behind it."
)

MODIFICATIONS = (
    "Not the full records as published: selected fields, processed by this project, with Flags "
    "derived from them. No registry endorses this project or is responsible for its analyses."
)


@dataclass(frozen=True)
class RuleText:
    name: str
    summary: str  # when the Flag is raised, in one sentence


RULES: dict[str, RuleText] = {
    retrospective_registration.RULE: RuleText(
        "Retrospective Registration",
        "Raised when the registration date is after the start date, compared at the precision "
        "both dates share.",
    ),
    start_date_conflict.RULE: RuleText(
        "Start-date Conflict Flag",
        "Raised when two Linked Registry Records each publish an actual start date and the two "
        "dates differ at the precision they share.",
    ),
    primary_outcome_count_differs.RULE: RuleText(
        "Primary-outcome-count indicator",
        "Raised when a record with posted results lists a different number of primary outcomes "
        "in its results than it registered.",
    ),
    implausible_value.RULE: RuleText(
        "Implausible Value Flag",
        "Raised when a field is impossible or ambiguous as published.",
    ),
}


def rule_text(rule: str) -> RuleText:
    return RULES.get(rule) or RuleText(humanise(rule), "")


@dataclass(frozen=True)
class RegistryText:
    name: str
    attribution: str
    terms_url: str | None = None


# Wording follows data/README.md, which holds the source terms in full.
REGISTRIES: dict[str, RegistryText] = {
    "clinicaltrials_gov": RegistryText(
        registry_name("clinicaltrials_gov"),
        "Source: ClinicalTrials.gov, a United States Government database operated by the "
        "U.S. National Library of Medicine",
        "https://clinicaltrials.gov/about-site/terms-conditions",
    ),
    "eudract": RegistryText(
        registry_name("eudract"),
        "Source: EU Clinical Trials Register, © European Medicines Agency",
        "https://www.clinicaltrialsregister.eu/disclaimer.html",
    ),
}


def registry_text(registry: str) -> RegistryText:
    return REGISTRIES.get(registry) or RegistryText(registry, f"Source: {registry}")


_FIELDS = {
    "primary_outcome_count": "Primary outcomes registered",
    "results_primary_outcome_count": "Primary outcomes in posted results",
    "start_date_basis": "Start date taken from",
    "published": "Published value",
}


def field_name(key: str) -> str:
    return _FIELDS.get(key) or humanise(key)


def humanise(key: str) -> str:
    return key.replace("_", " ").capitalize()


def value(raw) -> str:
    """A field value as shown. Only names from this project's code should be humanised first."""
    if raw is None:
        return "not stated"
    if isinstance(raw, bool):
        return "yes" if raw else "no"
    if isinstance(raw, list):
        return ", ".join(value(item) for item in raw)
    return str(raw)


def is_inferred(start_date_basis: str | None) -> bool:
    """Whether a start date was inferred by the pipeline, not published as a start date."""
    return start_date_basis is not None and StartDateBasis(start_date_basis).is_inferred


def amount(lag: int, precision: str) -> str:
    """A lag in the unit it was compared in ("3 months"), never converted to days."""
    return f"{lag} {precision}{'' if abs(lag) == 1 else 's'}"
