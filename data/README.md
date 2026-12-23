# Registry data in this repository: sources, modifications and terms

This repository's code is under the MIT licence (`LICENSE`). **The registry data are not.** That
covers everything under `data/`, and the real-payload test fixtures under `tests/fixtures/`. They
are third-party data, redistributed under the terms of their sources, which are summarised below.
No proprietary rights are asserted in any of them.

## What is here

- `data/snapshots/spike-2026-12-20.tar.gz`: the dated snapshot behind
  `docs/spike-report-2026-12-20.md` (issue #11). It holds 200 ClinicalTrials.gov study records,
  148 EU Clinical Trials Register records (537 country protocol texts) with excerpts from their
  results, the sampling frame (`selection.json`) and `manifest.json`. A copy of this notice is
  inside the archive as `NOTICE.md`. It is kept only so the spike can be reproduced.
- `data/hand-checks/<snapshot date>/`: random samples of Flags for the hand-check (issue #17),
  drawn by `scripts/hand_check.py`: registry IDs, links, and each Flag's statement with the dates or
  counts it rests on. `sample.json` says how many Flags each sample was drawn from. The
  2026-12-23 samples come from all 617,293 ClinicalTrials.gov studies and a random sample of 564
  EU Clinical Trials Register records whose numbers those studies list, both fetched that day. The
  snapshot itself is too large to keep here.
- Real-payload test fixtures, trimmed copies of records from the same snapshot and the same day:
  `tests/fixtures/live_recorded_pairs/`, `tests/fixtures/eudract_recruitment_start/` and
  `tests/fixtures/eudract_recruitment_start_anticipated/`. The other fixtures are hand-written
  test data, not registry records. Some of them use real-looking identifiers.

## Sources

- **ClinicalTrials.gov.** Source: ClinicalTrials.gov, a United States Government database
  operated by the U.S. National Library of Medicine (NIH, HHS). It was read through the API v2
  (https://clinicaltrials.gov/api/v2) at 2026-12-20T12:08:41Z (`manifest.json`, `fetched_at`). The
  date ClinicalTrials.gov last processed each record is in the record itself:
  `protocolSection.statusModule.lastUpdatePostDateStruct` (posted) and `lastUpdateSubmitDate`.
  Those fields are kept unchanged.
- **EU Clinical Trials Register.** Source: EU Clinical Trials Register
  (https://www.clinicaltrialsregister.eu), © European Medicines Agency. EMA is acknowledged as the
  source of this material. Data accessed on 2026-12-20: protocol texts at 2026-12-20T12:31:29Z
  (`manifest.json`), and results downloads later the same day.

All the data were processed for this repository (personal and contact data removed, see below) on
2026-12-23.

## Modifications

The data are not as published. Here is a complete list of the changes.

1. **Personal and contact data removed.** Names, e-mail addresses, telephone and fax numbers of
   people and of contact points were removed. The removal is done by
   `src/registration_scanner/personal_data.py`, applied with `scripts/strip_personal_data.py`. It
   is deterministic and repeatable, and every new fetch applies it before storing
   (`sources.store`). Removed fields:
   - ClinicalTrials.gov JSON:
     - `protocolSection.contactsLocationsModule.centralContacts`: central contacts, with name,
       role, phone, extension and e-mail.
     - `protocolSection.contactsLocationsModule.overallOfficials`: name, affiliation and role.
     - `protocolSection.contactsLocationsModule.locations`: the whole site list, with per-site
       contacts (name, role, phone, e-mail), facility, city, state, ZIP, country, geo-point and
       recruitment status. The pipeline and the report use none of it.
     - `protocolSection.sponsorCollaboratorsModule.responsibleParty.investigatorFullName`,
       `.investigatorTitle` and `.oldNameTitle`.
     - `resultsSection.moreInfoModule.pointOfContact`: title, organisation, e-mail, phone and
       extension.
     - `annotationSection.annotationModule.unpostedAnnotation.unpostedResponsibleParty`.
     - `protocolSection.referencesModule.references[].citation`: citation text with author names.
       Each reference keeps its PMID and type.
   - EU Clinical Trials Register protocol texts: every line of section B.5, "Contact point
     designated by the sponsor for further information on the trial". That is B.5.1 organisation
     name, B.5.2 functional name of contact point, B.5.3 address (street, town, post code,
     country), B.5.4 telephone, B.5.5 fax and B.5.6 e-mail, with any continuation lines. All other
     lines are verbatim, line ends included.
   - EU Clinical Trials Register results excerpts: the `<publicContact>` and `<scientificContact>`
     elements of each `<sponsor>`, with contact name, organisation, e-mail, telephone and fax.
   - German Clinical Trials Register (DRKS) record pages (no DRKS data are in this repository; this
     is what a new fetch stores): only the sections "Organizational Data", "Study Design",
     "Recruitment period and number of participants" and "Further identification numbers" are kept,
     verbatim from their heading to their last field, and e-mail addresses inside them are removed.
     Everything else on the page is removed, including title, summaries, addresses and contacts,
     funders, ethics committee, documents and publications.
   - ISRCTN registry records (no ISRCTN data are in this repository; this is what a new fetch
     stores): only the `<trial>` tag and the elements `isrctn`, `externalRefs`, `primaryStudyDesign`
     and `recruitmentStart` are kept, verbatim, and e-mail addresses inside them are removed.
     Everything else is removed, including title, summaries, ethics committees, trial centres,
     contacts, sponsors, funders, results and publications.
   - EU Clinical Trials Information System (CTIS) records (no CTIS data are in this repository; this
     is what a new fetch stores): only the trial number, EU start date, trial region, countries
     outside the EEA, transition status and EudraCT number, secondary identifying numbers, estimated
     recruitment start date, and each application's type, submission date and decision date are kept
     (`CTIS_KEPT`), and e-mail addresses inside them are removed. Everything else is removed,
     including titles, objectives, products, sponsors and their contacts, trial sites and
     investigators, events, results and documents.

   E-mail addresses were removed entirely. Before the removal they occurred in the snapshot 748
   times. None remain. (The source terms forbid using registry e-mail addresses for marketing or
   other promotional purposes.)
2. **EU Clinical Trials Register results reduced.** Each results download (a zip of the results
   XML and any PDFs) is reduced to the `<trialInformation>` element of its latest results XML, kept
   verbatim apart from the removal above. In the snapshot these excerpts are in
   `eudract_results.json`, keyed by EudraCT number, with `http_status: 404` where no results are
   posted.
3. **Snapshot packaging.** Records are stored one JSON file per record (ClinicalTrials.gov: the API
   response; EU Clinical Trials Register: `{"eudract_number", "protocols": {country: text}}`),
   re-serialised with sorted keys. The archive was rebuilt reproducibly (`scripts/pack_snapshot.py`).
4. **Test fixtures trimmed**, in addition to the removals above:
   - ClinicalTrials.gov: only `hasResults` and the `protocolSection` identification, status,
     design and outcomes modules are kept (plus `resultsSection.outcomeMeasuresModule` where the
     test needs it). Those modules are unchanged, and all other modules are dropped.
   - EU Clinical Trials Register protocol texts: the summary header and sections A, N and P are kept
     verbatim. The bodies of all other sections are dropped and only their headings are kept.
   - Results: the `<trialInformation>` excerpt with its `<sponsors>` block dropped.
   - `eudract_recruitment_start_anticipated/clinicaltrials_gov/NCT03953456.json` is the same record
     with `startDateStruct.type` changed from `ACTUAL` to `ESTIMATED`. It is a constructed test
     case, not what the registry publishes.

## A dated snapshot, not kept current

These data are a snapshot of 2026-12-20 and will not be updated. The registries change daily. For
current information, use the registries themselves: https://clinicaltrials.gov and
https://www.clinicaltrialsregister.eu.

## Disclaimers and terms

- ClinicalTrials.gov: the United States Government, HHS, NIH, NLM and their agencies, contractors
  and employees make no warranties, expressed or implied, about the data, and assume no liability
  for any party's use of any part of the database, or the results of such use. ClinicalTrials.gov
  is a United States Government database. The data carry an international copyright outside the
  United States and its territories or possessions, and some may be subject to the copyright of
  third parties. Terms: https://clinicaltrials.gov/about-site/terms-conditions.
- EU Clinical Trials Register: EMA and the national competent authorities assume no liability for
  any party's use of the database. Publication of a trial is not an endorsement of its scientific,
  clinical or ethical aspects. Protocol information is as supplied by the sponsors, and results as
  posted by the sponsor, marketing authorisation holder or PIP addressee. Reuse is allowed for
  non-commercial and commercial purposes provided EMA is acknowledged as the source in each copy.
  That permission does not cover content whose copyright belongs to third parties. Terms:
  https://www.clinicaltrialsregister.eu/disclaimer.html and
  https://www.ema.europa.eu/en/about-us/legal-notice.
- Neither the U.S. National Library of Medicine nor the European Medicines Agency endorses this
  project or its analyses, and neither is responsible for them. A Flag describes what a record says
  as published. It is not an allegation about a study or the people behind it.
- These data are not covered by the repository's code licence. Anyone who reuses them takes on the
  source terms above.
