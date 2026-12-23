"""Command line: fetch raw payloads into a snapshot, or run the pipeline on one.

    python -m registration_scanner fetch clinicaltrials_gov SNAPSHOT --ids NCT01 NCT02
    python -m registration_scanner fetch clinicaltrials_gov SNAPSHOT --query 'AREA[SecondaryId]EUDRACT' --limit 200
    python -m registration_scanner run SNAPSHOT flags.json
"""

from __future__ import annotations

import argparse
import datetime as dt

from . import pipeline
from .sources import SOURCES, store


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="registration-scanner")
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="fetch raw payloads into a dated snapshot")
    fetch.add_argument("registry", choices=sorted(SOURCES))
    fetch.add_argument("snapshot")
    what = fetch.add_mutually_exclusive_group(required=True)
    what.add_argument("--ids", nargs="+")
    what.add_argument("--query")
    fetch.add_argument("--limit", type=int)
    fetch.add_argument("--snapshot-date", type=dt.date.fromisoformat, default=dt.date.today())

    run = sub.add_parser("run", help="build the Flag dataset from a snapshot")
    run.add_argument("snapshot")
    run.add_argument("output")

    args = parser.parse_args(argv)
    if args.command == "fetch":
        source = SOURCES[args.registry]()
        payloads = (
            source.fetch_by_ids(args.ids) if args.ids else source.fetch_by_query(args.query, args.limit)
        )
        absent: list[str] = []

        def note_absent():
            for record_id, payload in payloads:
                if payload is None:
                    absent.append(record_id)
                yield record_id, payload

        n = store(source, note_absent(), args.snapshot, args.snapshot_date)
        print(f"stored {n} {args.registry} payloads in {args.snapshot}")
        if absent:
            print(f"not in the registry: {' '.join(absent)}")
    else:
        data = pipeline.run(args.snapshot, args.output)
        print(f"{len(data['records'])} records, {len(data['flags'])} flags -> {args.output}")
    return 0
