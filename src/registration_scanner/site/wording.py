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
from ..normaliser import ctis
from ..records import StartDateBasis
from ..registries import registry_name

NOTICE = (
    "A Flag is a reason to check, not proof. It describes what a Registry Record says as "
    "published; it is not an allegation about a study or the people behind it."
)

# For the download, which is reused without the site and the repository. From data/README.md.
DATA_TERMS = (
    "The registry data in this file are third-party data, redistributed under the terms of their "
    "sources (see attribution). They are not covered by the MIT licence of the project's code. "
    "The United States Government, HHS, NIH, NLM and their agencies, contractors and employees "
    "make no warranties, expressed or implied, about the ClinicalTrials.gov data, and assume no "
    "liability for any party's use of them, or the results of such use. EMA and the national "
    "competent authorities assume no liability for any party's use of the EU Clinical Trials "
    "Register data."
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
        "Raised when two Linked Registry Records each publish an actual start date that can be "
        "compared, and the two dates differ at the precision they share.",
        (
            "Take every pair of Registry Records joined by a Link, in either direction. A pair "
            "Linked from both sides counts once.",
            "Keep the pair only if both start dates are typed actual. An anticipated start, a "
            "start with no published type, and a EudraCT authorisation date standing in for a "
            "start date never raise this Flag. So an ISRCTN record never raises it: ISRCTN does not say "
            "whether its start date is planned or actual.",
            "A CTIS start covers the EU and EEA only, and other registries give the worldwide start. "
            "Keep a CTIS record only if CTIS states that the trial runs in the EU and EEA only, and "
            "its start does not look reset in the transition from EudraCT (see Start date). "
            "start_date_basis says which case applies.",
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
            "outcomes section. This project does not read outcome counts from other registries.",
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
            "Start dates typed anticipated are left out. So are those from ISRCTN, which publishes "
            "the anticipated or actual date without saying which: one that has not come yet can only "
            "be a plan. Other start dates with no type are included.",
            "start_date_before_1990: the start date's year is before "
            f"{EARLIEST_PLAUSIBLE_START_YEAR}, whatever its type or precision.",
            "If the start date in either check is a EudraCT authorisation date standing in for a "
            "start date, the Flag is still raised, so that nothing implausible is dropped. It is "
            "marked start_date_inferred, gives the date as inferred instead of published, and its "
            "description says the date is unreliable. start_date_basis names the published fields "
            "the date came from.",
            "ambiguous_day_month: a date field could not be read, and its text is a numeric date "
            "that gives two different calendar dates read day-first and month-first, such as "
            "03/04/2018. 25/04/2018 and 05/05/2018 are not ambiguous.",
            "impossible_date: a date field could not be read, and its text has the form of a date "
            "but is not one in any reading, such as 2018-02-30 or 31/02/2018.",
            "ambiguous_day_month and impossible_date apply to every registration and start date this project reads, "
            "planned starts included, and, for EudraCT, to each country's entry and authorisation dates. Numeric dates may use "
            "slashes, dots or hyphens; a two-digit year is read as 20yy. Other unreadable text "
            "raises no Flag, but is shown on the record as published and unreadable.",
            "One Flag is raised per finding, so a record can have several.",
        ),
    ),
}


def rule_text(rule: str) -> RuleText:
    return RULES.get(rule) or RuleText(humanise(rule), "", ())


@dataclass(frozen=True)
class RegistryText:
    attribution: str
    terms_url: str | None = None


# Wording follows data/README.md, which holds the source terms in full.
REGISTRIES: dict[str, RegistryText] = {
    "clinicaltrials_gov": RegistryText(
        "Source: ClinicalTrials.gov, a United States Government database operated by the "
        "U.S. National Library of Medicine",
        "https://clinicaltrials.gov/about-site/terms-conditions",
    ),
    "eudract": RegistryText(
        "Source: EU Clinical Trials Register, © European Medicines Agency",
        "https://www.clinicaltrialsregister.eu/disclaimer.html",
    ),
}


def registry_text(registry: str) -> RegistryText:
    return REGISTRIES.get(registry) or RegistryText(f"Source: {registry_name(registry)}")


_FIELDS = {
    "primary_outcome_count": "Primary outcomes registered",
    "results_primary_outcome_count": "Primary outcomes in posted results",
    "start_date_basis": "Start date taken from",
    "published": "Published value",
    "inferred": "Inferred value",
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


def unreadable_dates(record: dict, name: str) -> str | None:
    """What to show for text the registry publishes for a date but that is not a readable date.

    `name` is "registration_date" or "start_date". The start date covers every other date
    field, because EudraCT's start date is taken from those. Such a field is named, since it is
    not itself a published start date.
    """
    shown = [
        ("" if d["field"] == name else f"{humanise(d['field']).lower()} ")
        + f"published but unreadable: “{d['published']}”"
        + (f" ({d['type']})" if d["type"] and name == "start_date" else "")
        for d in record["unparsed_dates"]
        if (d["field"] == "registration_date") == (name == "registration_date")
    ]
    return "; ".join(shown) or None


def unused_registration_date(record: dict) -> str | None:
    """Why a record has no registration date although its registry shows one, or None.

    A CTIS record that names the EudraCT number it was transitioned from has none in the dataset
    (ADR 0002), so "not stated" would be wrong.
    """
    if record["registry"] != ctis.REGISTRY or record["registration_date"]:
        return None
    if not any(s["type"] == ctis.EUDRACT_CODE for s in record["secondary_ids"]):
        return None
    return "not used: CTIS gives the day of the transition from EudraCT"


def is_inferred(start_date_basis: str | None) -> bool:
    """Whether a start date was inferred by the pipeline, not published as a start date."""
    return start_date_basis is not None and StartDateBasis(start_date_basis).is_inferred


def amount(lag: int, precision: str) -> str:
    """A lag in the unit it was compared in ("3 months"), never converted to days."""
    return f"{lag} {precision}{'' if abs(lag) == 1 else 's'}"
