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
from ..flags.implausible_value import EARLIEST_PLAUSIBLE_START_YEAR
from ..measures import MANDATE_YEAR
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
    """All the site says about a rule. Record pages show `summary`; the methods page shows
    `summary` and `method`, so the two cannot disagree."""

    name: str
    summary: str  # when the Flag is raised, in one sentence
    method: tuple[str, ...]  # the steps to reproduce it, given the methods page's shared sections


RULES: dict[str, RuleText] = {
    retrospective_registration.RULE: RuleText(
        "Retrospective Registration",
        "Raised when the registration date is after the start date, compared at the precision "
        "both dates share.",
        (
            "Take the record's registration date and start date. If either is missing or "
            "unreadable, the rule does not apply.",
            "Compute the Registration Lag at the precision both dates share. The Flag is raised "
            "when it is greater than 0. A lag of 0 days is registration on the start day and "
            "raises no Flag. A lag of 0 months or years is Order Undetermined and raises no Flag.",
            "The start date may be typed actual or anticipated, or have no type. The Flag states "
            "the type (start_date_type) and the published fields the date came from "
            "(start_date_basis).",
            "If the start date is a EudraCT authorisation date standing in for a start date, the "
            "Flag is still raised, marked start_date_inferred, and its description says the date "
            "is unreliable.",
            "The Flag is raised for every study type. It is marked shown_by_default only when the "
            "record's study type is interventional, because registration of observational studies "
            "is mostly optional.",
            f"If the start date's year is before {MANDATE_YEAR}, the Flag is marked "
            "pre_mandate_study: a Pre-mandate Study started before prospective registration "
            f"became an ICMJE requirement ({MANDATE_YEAR}), so registering afterwards was then "
            "expected. It is reported separately.",
        ),
    ),
    start_date_conflict.RULE: RuleText(
        "Start-date Conflict Flag",
        "Raised when two Linked Registry Records each publish an actual start date and the two "
        "dates differ at the precision they share.",
        (
            "Take every pair of Registry Records joined by a Link, in either direction. A pair "
            "Linked from both sides counts once.",
            "Keep the pair only if both start dates are typed actual. An anticipated start, a "
            "start with no published type, and a EudraCT authorisation date standing in for a "
            "start date never raise this Flag.",
            "Compare the two start dates at the precision both share. The Flag is raised when "
            "they differ by any amount: 2019-02 and 2019-02-11 agree, 2019-02-11 and 2019-02-12 "
            "do not.",
            "One Flag is raised per pair and shown on both records. It gives the difference "
            "(start_date_difference) in the unit named by compared_at, in days only when both "
            "dates have day precision (start_date_difference_days), and every reference the Link "
            "rests on (linked_via).",
        ),
    ),
    primary_outcome_count_differs.RULE: RuleText(
        "Primary-outcome-count indicator",
        "Raised when a record with posted results lists a different number of primary outcomes "
        "in its results than it registered.",
        (
            "Applies only to ClinicalTrials.gov records with posted results (hasResults) and an "
            "outcomes section. This project does not read outcome counts from EudraCT.",
            "Registered count: the number of entries in primaryOutcomes in the record's protocol "
            "section, as it stands in the snapshot.",
            "Results count: the number of outcome measures of type PRIMARY in the posted results.",
            "The Flag is raised when the two counts differ, in either direction. Only the counts "
            "are compared, not what the outcomes are.",
        ),
    ),
    implausible_value.RULE: RuleText(
        "Implausible Value Flag",
        "Raised when a date is impossible or ambiguous as published, or a start date is in the "
        f"future or before {EARLIEST_PLAUSIBLE_START_YEAR}.",
        (
            "future_start_date: the start date is after the snapshot date, compared at the start "
            "date's own precision, so a start in the snapshot's own month is not in the future. "
            "Start dates typed anticipated are left out; those with no type are included.",
            "start_date_before_1990: the start date's year is before "
            f"{EARLIEST_PLAUSIBLE_START_YEAR}, whatever its type or precision.",
            "ambiguous_day_month: a date field could not be read, and its text is a numeric date "
            "that gives two different calendar dates read day-first and month-first, such as "
            "03/04/2018. 25/04/2018 and 05/05/2018 are not ambiguous.",
            "impossible_date: a date field could not be read, and its text has the form of a date "
            "but is not one in any reading, such as 2018-02-30 or 31/02/2018.",
            "The last two apply to every date this project reads: the registration and start "
            "dates and, for EudraCT, each country's entry and authorisation dates. Numeric dates may use "
            "slashes, dots or hyphens; a two-digit year is read as 20yy. Other unreadable text "
            "raises no Flag.",
            "One Flag is raised per finding, so a record can have several.",
        ),
    ),
}


def rule_text(rule: str) -> RuleText:
    return RULES.get(rule) or RuleText(humanise(rule), "", ())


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
