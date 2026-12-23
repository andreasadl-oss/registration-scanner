# Registration Scanner

A public dashboard that flags anomalies in clinical trial registry records so that forensic metascientists and journalists know which records to check first. A flag is a reason to check, never evidence of misconduct.

## Language

### Records and studies

**Study**:
A research project, interventional or observational, that may be registered in one or more registries. "Trial" is used only for interventional studies.
_Avoid_: Trial (as the umbrella term), project

**Registry Record**:
One registry's entry for a Study, identified by that registry's ID.
_Avoid_: Registration, entry, trial (for the record itself)

**Link**:
An explicit reference from one Registry Record to another registry's ID for the same Study, for example a secondary ID.
_Avoid_: Match, duplicate

**Possible Match**:
Two Registry Records that look like the same Study by similarity (title, sponsor, dates) but carry no Link. It is a weaker finding than a Link and never raises a Conflict Flag by itself.
_Avoid_: Fuzzy link, duplicate

**Verified Link**:
A Possible Match that a person has confirmed by hand, recorded with who confirmed it, when, and on what evidence. It can raise Conflict Flags, which show that they rest on a human judgement.
_Avoid_: Manual link, confirmed match

**Unresolved Group**:
Registry Records joined by Links in which one registry appears more than once, for example two ClinicalTrials.gov records that list the same EudraCT number. They may be several Studies, so the group is shown as such, gets no Study-level result (it is Not Assessed) and raises no Conflict Flags.
_Avoid_: Duplicate, cluster

**Conflict Flag**:
A Study Flag raised when two Linked Registry Records disagree on the same field, for example different start dates. Start dates are compared only when both records publish an actual start date (ADR 0002), and a CTIS start, which covers the EU/EEA only, only for a trial that runs nowhere else; a date the pipeline infers, such as EudraCT's authorisation stand-in, never raises one.
_Avoid_: Mismatch, discrepancy flag

### Flags

**Flag**:
A deterministic, reproducible marker showing that one specific rule was met by one or more Registry Records as published. It is either a Record Flag or a Study Flag. It describes what the records say, not what happened in the Study, and it is a reason to check, never an allegation.
_Avoid_: Red flag, violation, suspicion, misconduct signal

**Record Flag**:
A Flag that rests on one Registry Record alone.
_Avoid_: R flag

**Study Flag**:
A Flag that rests on all the Registry Records we have for one Study, which may be only one. It states what those records say together and how many registries it rests on, never that it holds everywhere.
_Avoid_: S flag, trial flag

**Registration Lag**:
The registration date minus the study start date, in days. It can be negative (registered before start) or positive.
_Avoid_: Delay, registration delay

**Retrospective Registration**:
A Record Flag raised when Registration Lag is greater than 0 days, compared at the precision both dates share. It always records which kind of start date it used (anticipated or actual). By default it applies only to interventional studies, because registration of observational studies is mostly optional.
_Avoid_: Late registration, non-prospective registration

**Study-level Retrospective Registration**:
A Study Flag raised when the earliest public registration among a Study's Registry Records is later than every actual start date they publish. If the published dates give different answers, the result is "depends on which start date" and no Flag is raised.
_Avoid_: Late everywhere

**Not Assessed**:
The Study-level state used when the Registry Records we have don't give an answer. It always comes with its reason, for example that none of them gives a start date marked as actual. It describes our data, not whether the answer can be known.
_Avoid_: Undeterminable, can't be determined, unknown

**Pre-mandate Study**:
A study that started before prospective registration became an ICMJE requirement (2005). Its Retrospective Registration is reported separately, because registering afterwards was then expected rather than anomalous.
_Avoid_: Legacy trial, old trial

**Order Undetermined**:
The state of a Registry Record whose registration date and start date fall in the same month (or year) at the precision both share, so it is unknowable which came first. It is shown separately and never raises Retrospective Registration.
_Avoid_: Ambiguous, unknown lag

**Primary-outcome-count indicator**:
A Record Flag raised when a Registry Record with posted results lists a different number of primary outcomes in its results than it registered. It is a reason to run a proper outcome-switching check, not evidence of one.
_Avoid_: Mismatch, outcome switching

**Implausible Value Flag**:
A Record Flag raised when a field in a Registry Record is impossible or ambiguous as published, for example a start date in the future, before 1990, or in an ambiguous day/month format. It is shown alongside the other Flags rather than being filtered out.
_Avoid_: Data error, invalid record

**Hand-check**:
A person's comparison of a reproducible random sample of 50 flagged Registry Records per Flag with their source, published on the methods page before that Flag goes public. Each record gets one of three outcomes: real anomaly (the source shows what the Flag describes, and it is not explained by an error in the data), data error (the Flag rests on a value that is wrong in the registry or was read wrongly), or can't tell (the source does not settle it). An outcome describes the record, never the people behind it.
_Avoid_: Validation, verification, audit, confirmed case
