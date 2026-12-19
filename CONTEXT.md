# Registration Scanner

A public dashboard that flags anomalies in clinical trial registry records so that forensic metascientists and journalists know which records to check first. A flag is a reason to check, never evidence of misconduct.

## Language

**Flag**:
A deterministic, reproducible marker on a registry record showing that one specific rule was met. It is a reason to check the record, never an allegation.
_Avoid_: Red flag, violation, suspicion, misconduct signal

**Registration Lag**:
The registration date minus the study start date, in days. It can be negative (registered before start) or positive.
_Avoid_: Delay, registration delay

**Retrospective Registration**:
A Flag raised when Registration Lag exceeds an explicit, per-registry threshold. It always records which kind of start date it used (anticipated or actual). By default it applies only to interventional studies, because registration of observational studies is mostly optional.
_Avoid_: Late registration, non-prospective registration

**Pre-mandate Study**:
A study that started before prospective registration became an ICMJE requirement (2005). Its Retrospective Registration is reported separately, because registering afterwards was then expected rather than anomalous.
_Avoid_: Legacy trial, old trial
