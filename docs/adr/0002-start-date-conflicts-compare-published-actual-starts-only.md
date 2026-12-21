# Start-date Conflict Flags compare only published actual start dates

EudraCT protocols publish no start date. The pipeline stood in an authorisation date for it (per country, the later of the competent authority decision and the ethics committee opinion, then the earliest country), following `ctrdata`. In the spike (`docs/spike-report-2026-12-20.md`) that stand-in raised a start-date Conflict Flag on 88% of Linked ClinicalTrials.gov–EudraCT pairs, and agreed with ClinicalTrials.gov's actual start in only 5% of pairs. It was comparing an authorisation date with an enrolment date, not two registries disagreeing.

A start-date Conflict Flag is raised only when both Linked Registry Records publish an actual start date. For EudraCT that is the "actual start date of recruitment" in the results section, where results are posted (58% of Linked pairs in the spike; it agreed with ClinicalTrials.gov's actual start in 81%). A date we infer, such as the authorisation stand-in, stays on the record with its basis but never raises a Flag alone. Conflict Flags stay in v1 for every registry pair that publishes actual start dates (ISRCTN, DRKS and others as they are added).

## Considered options

- Keep the authorisation stand-in: near-universal Flags, mostly noise.
- Drop start-date Conflict Flags from v1: loses the Flag for registries that do publish actual start dates.
- Compare published actual start dates only (chosen): fewer Flags, each resting on what two registries published.

## Consequences

- Coverage is partial and biased: on the EudraCT side only trials with posted results get a comparable start date. The coverage and methods pages must say so.
- Whether EudraCT's recruitment start means the first EU site or the first site anywhere is unverified; if it is EU-only, some multinational trials will differ for that reason. The 50-record hand-check per Flag (#17) is where this shows up.
- Retrospective Registration on a EudraCT record states which start-date basis it used, and is unreliable where only the authorisation stand-in exists.
