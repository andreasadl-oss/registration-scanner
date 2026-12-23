# Test fixtures

Each directory is a snapshot (`manifest.json` plus `<registry>/<id>.json` payloads) for one test
scenario.

**Real-payload fixtures.** `live_recorded_pairs/`, `eudract_recruitment_start/` and
`eudract_recruitment_start_anticipated/` hold records from ClinicalTrials.gov (a United States
Government database, U.S. National Library of Medicine) and the EU Clinical Trials Register
(© European Medicines Agency; EMA is acknowledged as the source). They were recorded on 2026-12-20
from the same sources as the spike snapshot. They are trimmed to the parts the tests read, with
personal and contact data removed (`scripts/strip_personal_data.py --check` verifies that).
`eudract_recruitment_start_anticipated` changes one start-date type. See `data/README.md` for the
attribution, the full list of modifications, the disclaimers and the source terms. These data
are not covered by the repository's code licence.

All other fixtures are hand-written test data, not registry records. Some use real-looking
identifiers.

`site_dataset/flags.json` is not a snapshot but a small hand-written Flag dataset (the pipeline's
output shape), used to build the site. NCT09000006 carries hostile text on purpose.
