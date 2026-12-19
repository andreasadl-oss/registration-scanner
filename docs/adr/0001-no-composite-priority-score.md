# No composite priority score; Flags describe records

The original handover proposed ranking anomalies by `Priority = Σ(Flags) × log(Citations + 1)`. We do not compute or show any composite score. Users filter by Flag and may sort by citation count, but no number labelled "priority" or "suspicion" exists.

A single ranked list of the most prominent "suspicious" trials reads as an accusation, however neutral the wording, and is where the legal and reputational risk of a public dashboard sits. Keeping Flags as statements about what a Registry Record says ("registration date 212 days after start date") keeps every displayed claim checkable against the source record.

## Considered options

- Composite score, as in the handover: most convenient for triage, highest legal risk.
- Ranking for vetted users only: adds account management and still produces the ranked list.
- Filter + sort by citations (chosen): users get most of the triage value without a published score.

## Consequences

Every record page links to its source record, shows the WHO snapshot date, and offers "report an error / add context", with a public correction log.
