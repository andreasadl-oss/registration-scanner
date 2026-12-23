# Start-date Conflict Flags compare only published actual start dates

EudraCT protocols publish no start date. The pipeline stood in an authorisation date for it (per country, the later of the competent authority decision and the ethics committee opinion, then the earliest country), following `ctrdata`. In the spike (`docs/spike-report-2026-12-20.md`) that stand-in raised a start-date Conflict Flag on 88% of Linked ClinicalTrials.gov–EudraCT pairs, and agreed with ClinicalTrials.gov's actual start in only 5% of pairs. It was comparing an authorisation date with an enrolment date, not two registries disagreeing.

A start-date Conflict Flag is raised only when both Linked Registry Records publish an actual start date. For EudraCT that is the "actual start date of recruitment" in the results section, where results are posted (58% of Linked pairs in the spike; it agreed with ClinicalTrials.gov's actual start in 81%). A date we infer, such as the authorisation stand-in, stays on the record with its basis but never raises a Flag alone. Conflict Flags stay in v1 for every registry pair that publishes actual start dates (DRKS and others as they are added; not ISRCTN, see below).

## Considered options

- Keep the authorisation stand-in: near-universal Flags, mostly noise.
- Drop start-date Conflict Flags from v1: loses the Flag for registries that do publish actual start dates.
- Compare published actual start dates only (chosen): fewer Flags, each resting on what two registries published.

## Consequences

- Coverage is partial and biased: on the EudraCT side only trials with posted results get a comparable start date. The coverage and methods pages must say so.
- EudraCT's recruitment start is the first site anywhere in the world, not the first EU site, as far as the register's own data show (spike report, "Update 2026-12-21"). In 37 of the 81 Linked trials with both dates (46%) it is earlier than the earliest EU authorisation, which no EU site may precede; and the results section reports the whole trial, with a "Worldwide total" of subjects beside the "EEA total" and the recruitment start beside the "Global end of trial date". So it is comparable with ClinicalTrials.gov's start, which is also worldwide. EMA's results guidance itself is still unread (eudract.ema.europa.eu was not reachable); check it when it is. The 50-record hand-check per Flag (#17) is where a mismatch would show up.
- ISRCTN publishes one recruitment start date and never says whether it is planned or actual (no type in any of 240 live records checked on 2026-12-23). It is kept untyped, so an ISRCTN record never raises a start-date Conflict Flag, even when Linked. This overrides the ISRCTN vs ClinicalTrials.gov Conflict Flag that issue #19 asked for (maintainer decision, 2026-12-23). ISRCTN's own Retrospective Registration Flags use that date and say that its kind is not stated.
- Retrospective Registration on a EudraCT record states which start-date basis it used, and is unreliable where only the authorisation stand-in exists. Such Flags are marked `start_date_inferred` and say so in their description.
