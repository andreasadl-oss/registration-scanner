"""The derived Flag dataset: what the pipeline publishes.

Shape (JSON):

    {
      "snapshot_date": "YYYY-MM-DD",
      "sources": {<registry>: {...provenance from the snapshot manifest}},
      "records": [{registry, id, url, study_type, registration_date, start_date,
                   start_date_basis, inferred_start_date, compared_precision, registration_lag, registration_lag_days,
                   registration_lag_min_days, registration_order, unparsed_dates,
                   pre_mandate_study, secondary_ids,
                   primary_outcome_count, results_posted, results_primary_outcome_count}],
      "links":   [{source: {registry, id}, target: {registry, id}, via}],
      "flags":   [{rule, records: [{registry, id}], values, description, ...measures}]
    }

`url` is the public page of the record at its registry (null if it has none).

`start_date` is {date, precision, type}, with its basis beside it in
`start_date_basis` (null when there is no start date). `inferred_start_date` is a
start date the pipeline infers, not one the registry publishes ({date, precision,
type, basis}), e.g. EudraCT's authorisation stand-in. Bases are `StartDateBasis` values.

`registration_lag` is in units of `compared_precision`; `registration_lag_days` is null
unless that is days. `registration_lag_min_days` is the smallest lag in days that the
published dates allow (earliest possible registration date minus latest possible start
date), so that lags of any precision can be ordered and compared with a number of days
without inventing one. It is a lower bound, not the lag. Null without both dates.

`unparsed_dates` is [{field, published, type}]: each date the registry publishes whose text
could not be read as a date, verbatim, whether or not it raised a Flag. `field` is
"registration_date" or "start_date" or, for EudraCT, "registration_date" or a date the start
date is taken from ("recruitment_start_date", "competent_authority_decision_date",
"ethics_committee_opinion_date"). DRKS and CTIS publish an actual and a planned start: both are
"start_date", told apart by `type`, so a record can have one here beside a `start_date` that was read.

An Implausible Value Flag gives the value as `values.published`, or as `values.inferred` when
it is a start date the pipeline infers. A Flag resting on a start date that was read says
which kind in `start_date_inferred`.

A start-date Conflict Flag gives `start_date_difference` in units of `values.compared_at`;
`start_date_difference_days` is null unless that is "day". Its `values.linked_via` is
[{listed_in: {registry, id}, reference}]: each ID reference the Link rests on, as published,
and the record that lists it.

`links` are the explicit ID references between records: `source` lists the reference
`via`, which names `target`.

Records carry the fields the Flags rest on, not a bulk copy of the registry entry.
"""

from __future__ import annotations

from .flags import Flag
from .linker import Link
from .measures import is_pre_mandate_study, registration_timing
from .records import RegistryRecord
from .snapshot import Snapshot


def _record(r: RegistryRecord) -> dict:
    timing = registration_timing(r)
    return {
        "registry": r.registry,
        "id": r.id,
        "url": r.url,
        "study_type": r.study_type.value if r.study_type else None,
        "registration_date": r.registration_date.to_json() if r.registration_date else None,
        "start_date": r.start_date.date.to_json() if r.start_date else None,
        "start_date_basis": r.start_date.basis.value if r.start_date else None,
        "inferred_start_date": r.inferred_start_date.to_json() if r.inferred_start_date else None,
        "compared_precision": timing.precision.value if timing else None,
        "registration_lag": timing.lag if timing else None,
        "registration_lag_days": timing.lag_days if timing else None,
        "registration_lag_min_days": timing.lag_min_days if timing else None,
        "registration_order": timing.order.value if timing else None,
        "unparsed_dates": [d.to_json() for d in r.unparsed_dates],
        "pre_mandate_study": is_pre_mandate_study(r),
        "secondary_ids": [{"id": s.id, "type": s.type} for s in r.secondary_ids],
        "primary_outcome_count": r.primary_outcome_count,
        "results_posted": r.results_posted,
        "results_primary_outcome_count": r.results_primary_outcome_count,
    }


def build(snapshot: Snapshot, records: list[RegistryRecord], links: list[Link], flags: list[Flag]) -> dict:
    return {
        "snapshot_date": snapshot.snapshot_date.isoformat(),
        "sources": snapshot.sources,
        "records": [_record(r) for r in sorted(records, key=lambda r: (r.registry, r.id))],
        "links": [{"source": l.source.ref, "target": l.target.ref, "via": l.via} for l in links],
        "flags": [f.to_json() for f in flags],
    }
