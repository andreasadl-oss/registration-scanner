# Plan (from the design grilling, 2026-12-19)

Terms are defined in `GLOSSARY.md`. Prior work: `docs/prior-work-scan-2026-12-19.md`.

## Product
- Public, read-only dashboard for forensic metascientists and journalists: a triage list of Registry Records worth checking.
- Scope: all registered Studies. Retrospective Registration applies to interventional Studies by default; observational behind a toggle. Pre-mandate Studies (start before 2005) are reported separately.
- No composite score (ADR 0001). Filter by Flag; sort by citations, Registration Lag, etc.
- Every record: source link, WHO snapshot date, "report an error / add context", public correction log. Wording describes the record, never the people.

## Flags in v1
- Retrospective Registration (lag > 0 days at shared precision; Order Undetermined shown separately).
- Implausible Value Flags.
- Conflict Flags between Linked Registry Records (explicit ID links only).
- Outcome indicator A: number of registered primary outcomes differs from number of primary outcomes in posted results (ClinicalTrials.gov).

## Later
- Verified Links by hand; Possible Matches as their own finding.
- Outcome indicator B (primary outcome edited after start date, via version history): stretch.
- LLM outcome-switching checks: out of scope; possibly hand off flagged records to an existing tool (RegCheck).
- Citation counts via OpenAlex.

## Data
- Now: ClinicalTrials.gov API, EU registers (EudraCT, CTIS), ISRCTN, DRKS. Reuse what `ctrdata` already handles where possible.
- WHO ICTRP full dataset once access is granted (request sent). If refused, state the coverage honestly.

## QA
- Unit tests with hand-computed fixtures for every flag rule; the pipeline target is 100%.
- Before a Flag goes public: hand-check 50 random flagged records, publish the split real anomaly / data error / can't tell.

## Stack
- Python pipeline; static site on GitHub Pages, rebuilt weekly by a scheduled GitHub Action. Code MIT; publish derived Flags plus links, not bulk copies of records.

## First step: spike (1–2 days)
Take ~200 ClinicalTrials.gov records that list an EU register ID. Fetch both sides and measure, per Linked pair:
- which date fields parse, their precision, and whether the start date is anticipated or actual;
- Retrospective Registration on each side, and start-date Conflict Flags;
- whether results are posted and primary outcome counts are comparable (indicator A).
Output: a short table, "field X usable in N% of pairs", plus the flag rates.
