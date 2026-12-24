"""Check that live registries still give the dates the Flags rest on.

    python scripts/smoke_check.py clinicaltrials_gov [eudract ...]

Fetches one known record per registry through the real source and normaliser. A page or API that
changed often still parses, but gives a missing date, or a start date from a fallback field
(docs/registries.md). So both dates must be there and the start date must come from the expected
field. Nothing is stored, and only record IDs and problems are printed.
"""

from __future__ import annotations

import argparse

from registration_scanner.normaliser import NORMALISERS
from registration_scanner.personal_data import strip
from registration_scanner.records import StartDateBasis
from registration_scanner.sources import SOURCES

#: Per registry: a record that has both dates, and the field its start date is published in.
KNOWN = {
    "clinicaltrials_gov": ("NCT04368728", StartDateBasis.START_DATE),
    "ctis": ("2025-525080-32-00", StartDateBasis.CTIS_START_EU_ONLY),
    "drks": ("DRKS00000001", StartDateBasis.DRKS_ACTUAL_START),
    "eudract": ("2018-002740-82", StartDateBasis.RECRUITMENT_START),
    "isrctn": ("ISRCTN50189673", StartDateBasis.ISRCTN_RECRUITMENT_START),
}


def problems(registry: str, payload: dict | None) -> list[str]:
    """What is wrong with the known record's payload, as the registry returned it."""
    if payload is None:
        return ["the registry no longer returns the record"]
    record = NORMALISERS[registry](strip(registry, payload))
    expected = KNOWN[registry][1]
    found = []
    if record.registration_date is None:
        found.append("no registration date")
    if record.start_date is None:
        found.append("no start date")
    elif record.start_date.basis is not expected:
        found.append(f"start date from {record.start_date.basis.value!r}, expected {expected.value!r}")
    return found


def check(registry: str) -> bool:
    record_id = KNOWN[registry][0]
    try:
        [(_, payload)] = SOURCES[registry]().fetch_by_ids([record_id])
        found = problems(registry, payload)
    except Exception as error:  # any failure here means the source is broken; report the others too
        found = [f"{type(error).__name__}: {error}"]
    print(f"{registry} {record_id}: {'; '.join(found) or 'ok'}", flush=True)
    return not found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("registries", nargs="+", choices=sorted(KNOWN))
    results = [check(registry) for registry in parser.parse_args(argv).registries]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
