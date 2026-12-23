"""Spike (issue #11): select ~200 ClinicalTrials.gov studies listing a EudraCT number,
fetch both sides of each Link into a dated snapshot, and record how they were chosen.

    PYTHONPATH=src python3 scripts/spike_fetch.py data/snapshots/spike-2026-12-20 [--n 200]
    PYTHONPATH=src python3 -m registration_scanner run data/snapshots/spike-2026-12-20 flags.json

Selection (deterministic for a given registry state):
1. Sampling frame: every study matching the API v2 query
   `filter.advanced=AREA[SecondaryIdType]EUDRACT_NUMBER` (a secondary ID typed as a EudraCT
   number), keeping those where such an ID contains a well-formed EudraCT number outside the
   CTIS series (middle block < 500000; CTIS numbers are never in the EU Clinical Trials Register).
2. Sort the frame by NCT ID and take every k-th study, k = floor(frame size / n), from the first.
3. Fetch those studies, and every EudraCT number named in any of their secondary IDs.

The frame (all NCT IDs with their EudraCT numbers) is written to `selection.json` in the snapshot,
so the sample can be re-drawn without the live registry.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.parse
from pathlib import Path

from registration_scanner.linker import referenced_ids
from registration_scanner.sources import store
from registration_scanner.sources.base import http_get_json
from registration_scanner.sources.clinicaltrials_gov import API, ClinicalTrialsGovSource
from registration_scanner.sources.eudract import EudraCTSource

FRAME_FILTER = "AREA[SecondaryIdType]EUDRACT_NUMBER"


def eudract_numbers(text: str) -> list[str]:
    # CTIS numbers have the same form, with a 5 after the year.
    return sorted(i for i in referenced_ids(text) if i[0].isdigit() and i[5] != "5")


def frame() -> list[dict]:
    rows, token = [], None
    while True:
        params = {
            "filter.advanced": FRAME_FILTER,
            "fields": "NCTId,SecondaryIdInfo",
            "pageSize": 1000,
            "format": "json",
        }
        if token:
            params["pageToken"] = token
        page = http_get_json(f"{API}/studies?{urllib.parse.urlencode(params)}") or {}
        for study in page.get("studies", []):
            ident = study["protocolSection"]["identificationModule"]
            typed = [s["id"] for s in ident.get("secondaryIdInfos", []) if s.get("type") == "EUDRACT_NUMBER"]
            rows.append({"nct_id": ident["nctId"], "eudract_typed_ids": typed})
        token = page.get("nextPageToken")
        print(f"frame: {len(rows)}", file=sys.stderr)
        if not token:
            return sorted(rows, key=lambda r: r["nct_id"])


def eligible(row: dict) -> bool:
    return any(int(n.split("-")[1]) < 500000 for t in row["eudract_typed_ids"] for n in eudract_numbers(t))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot")
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--snapshot-date", type=dt.date.fromisoformat, default=dt.date.today())
    args = parser.parse_args()
    root = Path(args.snapshot)
    root.mkdir(parents=True, exist_ok=True)

    rows = frame()
    pool = [r for r in rows if eligible(r)]
    step = len(pool) // args.n
    sample = [pool[i * step]["nct_id"] for i in range(args.n)]

    ctgov = ClinicalTrialsGovSource()
    studies = {nct: payload for nct, payload in ctgov.fetch_by_ids(sample) if payload is not None}
    store(ctgov, studies.items(), root, args.snapshot_date)

    numbers: list[str] = []
    for payload in studies.values():
        ident = payload["protocolSection"]["identificationModule"]
        for s in ident.get("secondaryIdInfos", []):
            numbers += [n for n in eudract_numbers(s["id"]) if n not in numbers]

    eudract = EudraCTSource()
    not_in_register: list[str] = []

    def progress():
        for i, (number, payload) in enumerate(eudract.fetch_by_ids(numbers), 1):
            print(f"eudract {i}/{len(numbers)} {number}", file=sys.stderr)
            if payload is None:
                not_in_register.append(number)
            yield number, payload

    store(eudract, progress(), root, args.snapshot_date)

    (root / "selection.json").write_text(json.dumps({
        "clinicaltrials_gov_frame_query": f"{API}/studies?filter.advanced={FRAME_FILTER}",
        "frame_size": len(rows),
        "eligible_size": len(pool),
        "step": step,
        "sample": sample,
        "eudract_numbers_requested": numbers,
        "eudract_numbers_not_in_register": not_in_register,
        "frame": rows,
    }, indent=1))
    print(f"sample {len(sample)}; eudract requested {len(numbers)}, not found {len(not_in_register)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
