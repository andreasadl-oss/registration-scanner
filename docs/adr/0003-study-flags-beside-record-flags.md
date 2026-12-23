# Study Flags sit beside Record Flags and need an undisputed answer

A Record Flag for Retrospective Registration is true about its record but often misleading about the Study. In the spike snapshot, 28 of 148 Linked ClinicalTrials.gov records carry it. For 8 of those 28, another registry had the Study publicly on record before it started. We therefore compute registration timing for the Study as well, and split Flags into Record Flags (one Registry Record) and Study Flags (the Linked records of one Study compared). Record Flags stay visible: they are what each record says.

The Study-level rules are conservative, because a Study Flag is a stronger statement than a Record Flag:

- **Grouping follows chains of explicit Links, but only while each registry appears at most once.** Otherwise the records are an Unresolved Group: no Study-level result and no Conflict Flags, because the records may describe different Studies. Differing values are shown side by side without a Flag.
- **Only published actual start dates count**, as in ADR 0002. All of them are shown, per registry.
- **The Study is flagged as registered late only if that holds for every published actual start date.** If the dates disagree on the answer, the result is "depends on which start date".
- **A EudraCT entry dated before 22 March 2011 is not public registration.** That is the day the public EU Clinical Trials Register launched (EMA press release EMA/199558/2011). If it is the only entry before the start, the Study is neither on time nor late.
- **Where our records give no answer, the result is Not Assessed, with the reason.** The wording describes our data, not what can be known.
- **A Study found in one registry still gets a result, which says what it rests on** ("late in the 1 registry we checked") and names any registry ID it lists that we have no record for.

## Considered options

- Direct Links only: two ClinicalTrials.gov records that share a EudraCT number would each form a Study with the same EudraCT record, which would then count twice.
- Follow every chain: joins unrelated Studies. EudraCT number 2010-021398-36 is listed by a solid-tumour trial (NCT01391533) and a childhood malaria trial (NCT01445938).
- Use the earliest published actual start: simpler, but in the snapshot it flags 4 Studies, 3 of which are late by one registry's date and on time by the other's. One pair is exactly a year apart (2008-05-07 and 2009-05-07) and looks like a typo.

## Consequences

- 32 of 148 Linked Studies (22%) publish no start date marked as actual, so they get no Study-level answer. This falls mostly on older records.
- Unresolved Groups are rare: of 18,215 groups formed from ClinicalTrials.gov records listing a EudraCT number (queried 2026-12-23), 219 (1.2%) have more than two members. The share may change as registries are added.
- Study-level results cover only the registries we have. A Study may have been registered on time in one we don't. In the snapshot, 11 of the 12 Studies flagged as late were found in one registry only, and all 11 list a EudraCT number we have no record for.
- The dashboard lists one row per Study, not per Registry Record. A separate record view may be added later.
- Conflict Flags compare two records, so they are Study Flags.
