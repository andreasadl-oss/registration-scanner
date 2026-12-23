# Registries: what each one publishes, and what was decided

Read this before you touch a registry source, a normaliser, the Linker, or anything that uses
start or registration dates. The reasons and figures behind the date decisions are in
[ADR 0002](adr/0002-start-date-conflicts-compare-published-actual-starts-only.md); the exact
payloads are in the docstring of each `sources/<registry>.py`.

## Dates

| Registry | Registration date | Start date | Can raise a start-date Conflict Flag? |
|---|---|---|---|
| ClinicalTrials.gov | first submitted | typed actual or anticipated, worldwide | if actual |
| EudraCT | first entered in the database, earliest country | actual recruitment start from posted results, worldwide; otherwise an inferred authorisation date | only the recruitment start |
| DRKS | date of registration in DRKS | "Actual" and "Planned" are separate fields; actual is used first | if actual |
| ISRCTN | date the ID was assigned | "anticipated or actual", never says which: untyped | never |
| CTIS | first submission of the initial application; **none** for a trial transitioned from EudraCT | actual start in the EU/EEA; otherwise the estimated recruitment start | only for an EU/EEA-only trial whose start does not look reset |

## Decisions (maintainer, 2026-12-23)

1. **ISRCTN starts never raise a start-date Conflict Flag.** This overrides the criterion in #19.
2. **A future ISRCTN start is a plan**, so it raises no Implausible Value Flag. No rule flags a
   start planned implausibly far ahead, in any registry.
3. **A CTIS start is compared only for EU/EEA-only trials.** Elsewhere it is the EU start, not the
   Study's.
4. **A transitioned trial has no registration date on its CTIS record.** The date CTIS gives is the
   day of the transition. Its EudraCT record keeps its own.
5. **A transitioned trial's start that looks reset is not compared.** It is on or after the CTIS
   decision although the record's own estimated start is earlier.

In code, `StartDateBasis` carries 2, 3 and 5 (`may_be_planned`, `may_miss_earlier_start`). A date
typed actual is therefore **not** enough to compare it: check the basis too.

## Before collecting or publishing at scale

- **Terms of use are unread for DRKS, ISRCTN and CTIS.** A person must read them, and
  `data/README.md` and the site's attribution must then state them. Until then, commit no real
  records from these registries: their fixtures are invented.
- **DRKS** has a JSON export behind an "I accept the terms of use" box. Do not tick it in code. The
  source reads the public page instead, so a renamed date label reads as a missing date, not as an
  error. A smoke check must test that known records still give their dates.
- **CTIS** search lists at most 10,000 records, and the register held 13,106 on 2026-12-23. A full
  fetch needs split queries, which are not built. The API is undocumented.
- **ISRCTN** has no paging: only a limit.

## Adding a registry

1. `sources/<name>.py`, listed in `sources/__init__.py`. Fetch only, no parsing.
2. `normaliser/<name>.py`, listed in `normaliser/__init__.py`, and `StartDateBasis` values that name
   the published field.
3. Its ID pattern in `linker.py`, and the same in `site/static/common.js` for the lookup.
4. Removal rules in `personal_data.STRIPPERS`. A registry without them cannot be stored. Keep a short
   list of fields rather than removing known contacts.
5. A hand-written fixture in the registry's exact format, tested through the pipeline.
6. Its fields in `data/README.md`, and a row in the table above.
7. On the site: its name in `registries.py`, its note in `site/coverage.py`, its attribution in
   `site/wording.py`, and its dates and ID fields in `site/templates/methods.html`.

Ask of every date: is it actual or planned, does it cover the whole Study, and did the registry's own
migration change it? Check on live records before you trust a field name.
