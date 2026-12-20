"""The derived Flag dataset: what the pipeline publishes.

Shape (JSON):

    {
      "snapshot_date": "YYYY-MM-DD",
      "sources": {<registry>: {...provenance from the snapshot manifest}},
      "records": [{registry, id, study_type, registration_date, start_date,
                   compared_precision, registration_lag, registration_lag_days,
                   registration_order, pre_mandate_study, secondary_ids,
                   primary_outcome_count, results_posted, results_primary_outcome_count}],
      "flags":   [{rule, records: [{registry, id}], values, description, ...measures}]
    }

Records carry the fields the Flags rest on, not a bulk copy of the registry entry.
"""

from __future__ import annotations

from .dates import RegistryDate
from .flags import Flag
from .measures import is_pre_mandate_study, registration_timing
from .records import RegistryRecord
from .snapshot import Snapshot


def _date(d: RegistryDate | None) -> dict | None:
    if d is None:
        return None
    return {"date": d.iso(), "precision": d.precision.value, "type": d.type.value if d.type else None}


def _record(r: RegistryRecord) -> dict:
    timing = registration_timing(r)
    return {
        "registry": r.registry,
        "id": r.id,
        "study_type": r.study_type.value if r.study_type else None,
        "registration_date": _date(r.registration_date),
        "start_date": _date(r.start_date),
        "compared_precision": timing.precision.value if timing else None,
        "registration_lag": timing.lag if timing else None,
        "registration_lag_days": timing.lag_days if timing else None,
        "registration_order": timing.order if timing else None,
        "pre_mandate_study": is_pre_mandate_study(r),
        "secondary_ids": [{"id": s.id, "type": s.type} for s in r.secondary_ids],
        "primary_outcome_count": r.primary_outcome_count,
        "results_posted": r.results_posted,
        "results_primary_outcome_count": r.results_primary_outcome_count,
    }


def build(snapshot: Snapshot, records: list[RegistryRecord], flags: list[Flag]) -> dict:
    return {
        "snapshot_date": snapshot.snapshot_date.isoformat(),
        "sources": snapshot.sources,
        "records": [_record(r) for r in sorted(records, key=lambda r: (r.registry, r.id))],
        "flags": [f.to_json() for f in flags],
    }
