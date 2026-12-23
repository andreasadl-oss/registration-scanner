# Spike report: ClinicalTrials.gov records that list a EudraCT number (2026-12-20)

Issue #11, part of #2 (PRD #1). Terms as in `GLOSSARY.md`. A Flag describes what a record says as
published. It is a reason to check the record, never an allegation about the Study or the people
behind it. This report gives measurements only. The decision on which Flags reach v1 is #12.

The sections from "Summary" to "Observations" (except "Update 2026-12-21") describe the pipeline
as it was on 2026-12-20, with the EudraCT authorisation stand-in as the start date. Their numbers
reproduce at commit 7a55611, not at the current HEAD. "Update 2026-12-21" re-runs the same snapshot
after ADR 0002 (#24), and its numbers reproduce at HEAD. See "How to reproduce".

## Summary

- **Sample:** 200 ClinicalTrials.gov studies, drawn systematically from the 18,055 that list a
  EudraCT-typed secondary ID. 148 of them (74%) Link to a record in the EU Clinical Trials Register
  (EUCTR). Of the 52 that do not, 37 are adult phase 1 trials, which EUCTR does not publish.
- **Dates:** both registries publish readable registration dates on all 148 Linked pairs. The
  ClinicalTrials.gov start date is at day precision in 60% of pairs, month precision in 39%, and has
  no anticipated/actual type in 32% (older records). The EudraCT authorisation stand-in parses in 97%. The
  other 3% are third-country-only records, which have no authorisation dates.
- **Flags on the Linked records:** Retrospective Registration 19% on the CT.gov side (28/148,
  including 1 Pre-mandate Study) and 7% on the EudraCT side (10/148). Implausible Value 0% on both
  sides. Primary-outcome-count indicator 0% (all 85 CT.gov records with posted results list the
  same count in protocol and results).
- **Start-date Conflict Flag:** fires on 88% of Linked pairs (130/148), which is 92% of the pairs
  where both start dates exist. #8 predicted this. The flagged differences are mostly the
  authorisation stand-in against first enrolment: CT.gov's start is a median of 74 days away from the
  stand-in on day-precision pairs.
- **EudraCT results recruitment start (measurement only):** 58% of Linked pairs have one. It agrees
  with CT.gov's actual start at the shared precision in 81% of the pairs where both exist. The
  authorisation stand-in agrees in 5% of the same pairs.

## Update 2026-12-21: Conflict Flags on published actual starts only (#24, ADR 0002)

The pipeline now takes the EudraCT start date from the results' "Actual start date of
recruitment" where it is posted, typed actual. The authorisation stand-in stays on every record as
`inferred_start_date` with its basis, and is the start date (untyped) where no recruitment start is
posted. A start-date Conflict Flag needs both Linked start dates typed actual, so the stand-in,
anticipated starts and untyped CT.gov starts never raise one. Same snapshot, same 148 Linked pairs;
the pipeline gives 348 Registry Records and 88 Flags (was 184).

- **Start-date Conflict Flag: 9% of Linked pairs (13/148), was 88% (130/148).**
  - Computable on 46% of pairs (68/148): CT.gov start typed actual (66%) and a EudraCT
    recruitment start (58%). It fires on 19% of those (13/68). By precision: day 11/61 (18%),
    month 2/7 (29%).
  - Day differences of the 11 day-precision Flags: 4, 28, 40, 52, 75, 80, 82, 157, 169, 292 and
    365 days. The 365 is NCT00877877 (2009-05-07) against 2008-000369-44 (2008-05-07): the same
    day and month a year apart, which looks like a year typo on one side.
  - Coverage is partial and biased towards trials with posted EU results (ADR 0002).
- **Does the recruitment start mean the first EU site or the first site anywhere? The first site
  anywhere, as far as the published data show.** The results guidance itself could not be read
  here: EudraCT's documentation site (eudract.ema.europa.eu) is not reachable from this
  environment, and the EU CTR's public help, FAQ and glossary (clinicaltrialsregister.eu, read
  2026-12-21) do not define the field. The glossary defines only the protocol's "Proposed date of
  start of recruitment". The evidence from the register's own data:
  - The results section reports the whole trial, not the EU part: "Actual start date of
    recruitment" sits beside "Global end of trial date", and the subject counts are given as
    "Worldwide total" with "EEA total" separately.
  - In 37 of the 81 Linked trials with both dates (46%), the recruitment start is earlier than the
    earliest EU authorisation stand-in. No EU site may recruit before its country's authorisation,
    so those recruitment starts come from sites outside the EU.
  - Example: 2017-003194-33's only EU protocol (GB) was authorised 2017-10-03, but its results give
    a recruitment start of 2017-08-02, a worldwide total of 63 subjects and an EEA total of 0
    (results page, read 2026-12-21).
  - This matches CT.gov's start, which is also worldwide, and so suits the Conflict Flag. The
    guidance text is still unverified; check the EudraCT results user guide once it is reachable.
- **EudraCT-side Retrospective Registration: 21% (31/148), was 7% (10/148).** 25 of the 31 now
  compare "first entered in EudraCT" with the recruitment start, and 6 still use the stand-in.
  Those 6 are marked `start_date_inferred: true`, and their descriptions carry the caveat that the
  start date is inferred and unreliable.
  None of the 25 Linked CT.gov records has a Retrospective Registration Flag, and 22 of the 25 were
  registered on ClinicalTrials.gov on or before the EudraCT recruitment start. Because the recruitment start
  is worldwide, a EudraCT record entered after a trial started elsewhere is flagged even when the
  trial was registered on time in another registry. Each Flag states its `start_date_basis`, so
  these can be told apart. Whether such Flags should be shown is not decided here.
- **Retrospective Registration on the CT.gov side** is unchanged: 18% (27/148) shown by default.

## Selection and snapshot

- **Snapshot date:** 2026-12-20. ClinicalTrials.gov was fetched 12:08 UTC, EUCTR protocols 12:31
  UTC and EUCTR results afterwards. Times are in the snapshot's `manifest.json`.
- **Sampling frame:** every study returned by the ClinicalTrials.gov API v2 query
  `https://clinicaltrials.gov/api/v2/studies?filter.advanced=AREA[SecondaryIdType]EUDRACT_NUMBER`
  (18,348 studies). The frame keeps the 18,055 studies where such an ID contains a well-formed
  EudraCT number (`YYYY-NNNNNN-CC`) outside the CTIS series. CTIS series means a middle block of
  500000 or more: CTIS numbers are sometimes typed `EUDRACT_NUMBER` (e.g. `2025-523978-16`), and
  EUCTR never holds them.
  - The frame is a lower bound. Studies that list a EudraCT number under another type or in
    free text are not in it.
- **Draw:** the frame is sorted by NCT ID, and every 90th study (floor(18,055 / 200)) is taken,
  starting at the first. The API cannot sort by NCT ID (`sort=NCTId` returns HTTP 400), so the
  sort is done on the client.
  - The full frame is stored in the snapshot as `selection.json`, so the same 200 can be
    re-drawn without the live API.
- **Fetched:** the 200 studies (API v2 JSON), and every EudraCT number named in any of their
  secondary IDs (200 numbers). EUCTR was fetched through the pipeline's `EudraCTSource`: one summary
  search, then the full protocol text of every country. That is 537 country protocols.
  - 52 numbers have no EUCTR record: 37 adult phase 1 trials, 12 others in adult populations,
    3 others.
- **Pipeline:** `registration_scanner run` on the snapshot gives 348 Registry Records and 184 Flags.
- **Politeness:** requests were sequential, with at least 1 s between requests and the generic
  User-Agent `registration-scanner/0.1 (registry metadata research tool)`.

## How to reproduce

Two code versions reproduce different parts of this report from the same snapshot:

- **At HEAD:** "Update 2026-12-21", and every table and figure the current
  `scripts/spike_report.py` prints. The rows that depend on the start date now show the results
  recruitment start where it is posted, not the stand-in.
- **At commit 7a55611:** the 2026-12-20 sections ("Summary" to "Observations"), with the
  authorisation stand-in as the EudraCT start date: 184 Flags, Conflict Flag 130/148. Check out
  that commit (`git worktree add <dir> 7a55611`) and run the first, third and fourth commands
  below there. The second command does not exist at that commit and is not needed.

```sh
tar -xzf data/snapshots/spike-2026-12-20.tar.gz -C <scratch dir>
# At HEAD only: the snapshot keeps the EudraCT results apart, in eudract_results.json; put them
# into the payloads where the EudraCT source now stores them (no network):
PYTHONPATH=src python3 scripts/spike_fetch_eudract_results.py <scratch dir>/spike-2026-12-20 \
  --from <scratch dir>/spike-2026-12-20/eudract_results.json
PYTHONPATH=src python3 -m registration_scanner run <scratch dir>/spike-2026-12-20 flags.json
PYTHONPATH=src python3 scripts/spike_report.py <scratch dir>/spike-2026-12-20
```

To draw a new sample from the live registries, run `scripts/spike_fetch.py <snapshot>`, then
`scripts/spike_fetch_eudract_results.py <snapshot>` for the results section (the
`EudraCTSource` now fetches results itself). A new draw will differ as the registries change.

## Field usability over Linked pairs (n = 148)

A Linked pair is a CT.gov record and the EudraCT record it names in its secondary IDs.

| Field | Usable in | Precision | Anticipated / actual |
|---|---|---|---|
| CT.gov registration date (`studyFirstSubmitDate`) | 100% (148) | day 100% | actual (by definition) |
| CT.gov start date (`startDateStruct`) | 99% (147) | day 60% (89), month 39% (58) | actual 66% (98), anticipated 1% (1), **no type published 32% (48)** |
| EudraCT registration date (first entered, earliest country) | 100% (148) | day 100% | n/a |
| EudraCT authorisation stand-in (later of CA decision / EC opinion, earliest country) | 97% (143) | day 100% of those | none (a stand-in, not a start) |
| Both start dates present (Conflict Flag computable) | 96% (142) | day-level comparison possible in 57% (85) | |
| CT.gov registered primary outcome count | 100% (148) | | |
| CT.gov results posted | 57% (85) | | |
| CT.gov primary outcome count in results | 100% of those with results (85) | | |
| EudraCT lists a US NCT number (A.5.2) | 22% (32) | | |
| EudraCT lists an ISRCTN (A.5.1) | 7% (11) | | |
| EudraCT results with actual recruitment start | 58% (86) | day | actual (see the results section) |

- None of the published dates was unreadable on either side: 0 Implausible Value Flags for
  ambiguous or impossible dates.
- The 5 EudraCT records without a start stand-in are third-country-only records (`3RD`). They carry
  no section N, so they have no authorisation or ethics dates.
- Links: 79% of pairs are Linked from the CT.gov side only, and 21% from both sides (the EudraCT
  A.5.2 names the same NCT ID). One EudraCT record names the placeholder `NCT00000000`.

## Flag rates, on each side of the Link

The share of records with at least one Flag of each kind. The CT.gov, all sampled column includes
the 52 unlinked studies.

| Flag | CT.gov, Linked (148) | EudraCT, Linked (148) | CT.gov, all sampled (200) |
|---|---|---|---|
| Retrospective Registration (shown by default) | 18% (27) | 7% (10) | 21% (42) |
| Retrospective Registration, Pre-mandate Study | 1% (1) | 0% | 1% (2) |
| Implausible Value Flag (any kind) | 0% | 0% | 0% |
| Primary-outcome-count indicator | 0% | n/a (CT.gov only) | 0% |
| Start-date Conflict Flag (one per pair, on both records) | 88% (130) | 88% (130) | 65% (130) |

Registration order (a record state, not a Flag):

| State | CT.gov, Linked | EudraCT, Linked | CT.gov, all sampled |
|---|---|---|---|
| Registered before start | 70% (104) | 89% (132) | 68% (136) |
| Same day | 1% (1) | 1% (1) | 1% (2) |
| Registered after start | 19% (28) | 7% (10) | 22% (44) |
| Order Undetermined (same month at shared precision) | 9% (14) | 0% | 8% (17) |
| No start date | 1% (1) | 3% (5) | 0% (1) |

Notes on the rates:

- **CT.gov Retrospective Registration, all sampled (44 Flags).**
  - 24 compare by month against an untyped start date.
  - 4 compare by month against an actual start date.
  - 16 compare by day against an actual start date.
  - Lags range from 1 (day or month) to 3,676 days.
- **EudraCT Retrospective Registration (10).** These measure "first entered in EudraCT" against
  the authorisation stand-in, not against enrolment. Lags are 1, 10, 24, 27, 253, 280, 420, 702,
  1,273 and 1,617 days. A country's entry date can postdate its own authorisation: in
  2019-001979-36 GB was entered 2020-04-06 with a CA decision of 2019-12-20. The earliest country
  usually decides, though.
- **Implausible Value Flags (0).** Both registries publish ISO dates in this sample. Three CT.gov
  starts are typed anticipated. One of them is in the past (2024-12-01, NCT05390645). Following #9,
  an anticipated date is not flagged.
- **Primary-outcome-count indicator (0 of 85 with results).** All 85 have identical counts
  (58 with 1, 19 with 2, the rest 3 to 29). This rule compares against the *current* protocol
  section, which may be edited when results are submitted.

## Start-date Conflict Flags

The Flag fires when the two start dates differ at the precision both share. The EudraCT start is
always the authorisation stand-in: per country, the later of the competent authority (CA) decision
and the ethics committee (EC) opinion, then the earliest country.

- Pairs with both start dates: 142/148 (96%).
- **Conflict Flag raised: 130/142 (92%) of those, 88% of all Linked pairs.**

By CT.gov start-date type:

| CT.gov start type | Pairs with both | Conflict Flag | Share |
|---|---|---|---|
| actual | 94 | 90 | 96% |
| anticipated | 1 | 1 | 100% |
| none published | 47 | 39 | 83% |

By the precision of the comparison (the CT.gov side decides it, since the stand-in is always day):

| Compared at | Pairs with both | Conflict Flag | Share |
|---|---|---|---|
| day | 85 | 84 | 99% |
| month | 57 | 46 | 81% |

By which published date supplied the EudraCT stand-in (earliest country):

| Stand-in came from | Pairs with both | Conflict Flag | Share |
|---|---|---|---|
| CA decision | 76 | 70 | 92% |
| EC opinion | 63 | 57 | 90% |
| CA decision = EC opinion | 3 | 3 | 100% |

CT.gov start minus EudraCT stand-in, in calendar months, over all 142 pairs (flagged or not):

| Difference | Pairs |
|---|---|
| CT.gov earlier by more than 12 months | 3 |
| CT.gov earlier by 7–12 months | 4 |
| CT.gov earlier by 4–6 months | 8 |
| CT.gov earlier by 2–3 months | 10 |
| CT.gov earlier by 1 month | 11 |
| same month | 24 |
| CT.gov later by 1 month | 19 |
| CT.gov later by 2–3 months | 33 |
| CT.gov later by 4–6 months | 13 |
| CT.gov later by 7–12 months | 12 |
| CT.gov later by more than 12 months | 5 |

- Within one calendar month: 54/142 (38%).
- Day-precision pairs (85): the median absolute difference is 74 days, and 26% are within 30 days.
- The most common case is CT.gov's start falling 1 to 6 months after the EU authorisation. That is
  the gap between authorisation and first enrolment, which the stand-in cannot capture.
- A CT.gov start *before* the earliest EU authorisation (36 pairs) usually means sites outside the
  EU started first. NCT02586233 is an example: CT.gov start 2015-09, earliest EU authorisation
  2015-12-11.

## EudraCT results: actual start date of recruitment (measurement only)

This section was added at the coordinator's request. Flag rules are unchanged. EUCTR results come
from `ctr-search/rest/download/result/zip/xml/{EUDRACT}`: a zip of the results XML plus any PDFs,
0.3–0.6 MB each, and HTTP 404 when no results are posted. The download was cheap enough to fetch
for all 148 Linked trials, so no sample was needed. Only the `<trialInformation>` element of the
latest results version is kept, in the snapshot's `eudract_results.json`. Its
`recruitmentStartDate` is the "Actual start date of recruitment".

- Linked pairs whose EudraCT trial has posted results: 109/148 (74%).
- Of those, results with `recruitmentStartDate`: 86/109 (79%), which is **58% of Linked pairs**.
  Older results, such as 2008-005767-34, lack the field.
- Dates are published at day precision, and 11/86 (13%) fall on the 1st of a month.

How often each EudraCT date agrees with CT.gov's start at the shared precision:

| Pairs | EudraCT date | Pairs compared | Agree | Share |
|---|---|---|---|---|
| CT.gov start typed **actual** | results recruitment start | 68 | 55 | **81%** |
| CT.gov start typed **actual** | authorisation stand-in (pre-ADR 0002 start) | 64 | 3 | **5%** |
| any CT.gov start | results recruitment start | 85 | 66 | 78% |
| any CT.gov start | authorisation stand-in (pre-ADR 0002 start) | 80 | 4 | 5% |

- The stand-in row covers the same trials minus those with no stand-in (third-country-only records).
- CT.gov start minus results recruitment start, in calendar months: 67 pairs in the same month. The
  others: −3 (1), −2 (2), −1 (2), +1 (5), +2 (3), +3 (1), +5 (1), +6 (1), +9 (1), +12 (1).

## What the live payloads showed about the format assumptions

These were checked against real responses on 2026-12-20. Neither fetcher had run live before.

**ClinicalTrials.gov API v2:** matches the assumed paths (`identificationModule.secondaryIdInfos`,
`statusModule.studyFirstSubmitDate` and `startDateStruct`, `designModule.studyType`,
`outcomesModule.primaryOutcomes`, `resultsSection.outcomeMeasuresModule.outcomeMeasures[].type`,
`hasResults`).

- `startDateStruct.type` is absent on many older records: 32% of Linked pairs.
- Start dates are often at month precision.
- `EUDRACT_NUMBER`-typed IDs include CTIS numbers without the `-00` suffix.
- The `AREA[SecondaryIdType]EUDRACT_NUMBER` filter works.
- `sort=NCTId` is not supported.

**EUCTR protocol text:** matches the layout taken from ctrdata. The endpoints
(`rest/download/summary`, `rest/download/trial/{n}/{cc}`), the `Summary`/`EudraCT Number` header,
the section-letter field starts and ISO `YYYY-MM-DD` dates all held; all 537 country texts parsed.
Differences from the hand-written fixtures:

- **CRLF line ends.** The parser already handled them. Tabs occur inside labels
  (`B.1.3.4<TAB>Country`), and the summary lines pad with spaces
  (`EudraCT Number:          2015-001824-43`).
- **A.5 (other identifiers) lines are left out entirely when empty.** Only 28% of country texts
  have any A.5 line, and only 22% of trials name an NCT number. Links therefore come almost
  entirely from the CT.gov side.
- **Placeholders.** `A.5.1 ... number: ---` was read as an ISRCTN secondary ID. This is fixed:
  values with no letter or digit are treated as absent, with a real recorded fixture as the test.
  `NCT00000000` also occurs. It is kept as published and never Links.
- **No `Trial results:` line in the header**, even when the web page shows "View results". Results
  must come from the results download.
- **Statuses and third countries.** `Trial now transitioned` and `GB - no longer in EU/EEA` are
  common statuses. A third-country record appears as `Outside EU/EEA` on the summary
  `Trial protocol:` line, and its text has no section N, as predicted.
- **Coverage.** The register holds no record for 26% of the EudraCT numbers named on CT.gov,
  mostly adult phase 1 trials.

**Fetcher changes made:** a descriptive generic User-Agent, a 1 s delay between requests, and
retries on EUCTR. A EudraCT number with no register hit is skipped instead of being stored as an
empty record.

## Observations relevant to #12 (not a decision)

- **Start-date Conflict Flag.** With the authorisation stand-in it fires on almost every pair (92% of
  comparable pairs, 99% at day precision). It mostly measures the known gap between authorisation
  and enrolment. The results `recruitmentStartDate` is available for 58% of pairs and agrees with
  CT.gov's actual start in 81% of them. A Conflict Flag based on it would separate the remaining
  disagreements. This option was measured here, not implemented.
- **EudraCT-side Retrospective Registration.** It compares entry date with the stand-in, so it says
  little about enrolment (7% here).
- **CT.gov Retrospective Registration.** 32% of Linked CT.gov start dates have no type, and more
  than half of the Flags on the full sample rest on untyped month-precision starts. Every Flag
  records its start type, so this can be shown.
- **Primary-outcome-count indicator.** It never fired in 85 records with results. This suggests
  that comparing against the current protocol section is close to uninformative, and that
  version history (indicator B in the plan) would be needed.
- **Implausible Value Flags.** None fired on this sample. Both registries publish ISO dates.

## Data sources and attribution

- **ClinicalTrials.gov**, a United States Government database operated by the U.S. National Library of
  Medicine. Retrieved 2026-12-20 12:08 UTC through the API v2. The data are free to use, but they
  carry an international copyright outside the United States, and some may be subject to
  third-party copyright. The date ClinicalTrials.gov last processed each record is in the record
  (`lastUpdatePostDateStruct`).
- **EU Clinical Trials Register**, © European Medicines Agency, retrieved 2026-12-20 (protocols
  12:31 UTC, results later that day) from https://www.clinicaltrialsregister.eu. EMA is acknowledged
  as the source.
- Neither source endorses this analysis or is responsible for it. Both disclaim liability for any
  use of their data.
- The committed snapshot (`data/snapshots/spike-2026-12-20.tar.gz`, about 3.0 MB) is a dated copy and
  is not kept current. For current data, use the registries. It is not covered by the code
  licence, and no proprietary rights are asserted. It is modified from the payloads as fetched:
  - Personal and contact data were removed (names, e-mail addresses, telephone and fax numbers;
    CT.gov site lists and citation texts). Removing them changes none of the numbers in this report.
  - EUCTR protocol texts are otherwise verbatim.
  - The results are reduced to their `<trialInformation>` element.

  `data/README.md` lists every modification, gives the access dates, and states the disclaimers and
  source terms. A copy is in the archive as `NOTICE.md`.
- `docs/plan.md` says the project publishes derived Flags plus links, not bulk copies of records.
  This snapshot is kept only so the spike can be reproduced.
