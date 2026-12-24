"""Command line: fetch raw payloads into a snapshot, run the pipeline on one, or build the site.

    python -m registration_scanner fetch clinicaltrials_gov SNAPSHOT --ids NCT01 NCT02
    python -m registration_scanner fetch clinicaltrials_gov SNAPSHOT --query 'AREA[SecondaryId]EUDRACT' --limit 200
    python -m registration_scanner fetch clinicaltrials_gov SNAPSHOT --all
    python -m registration_scanner run SNAPSHOT flags.json
    python -m registration_scanner site build flags.json OUTPUT_DIR
"""

from __future__ import annotations

import argparse
import datetime as dt

from . import pipeline, site
from .site import content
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
    what.add_argument("--all", action="store_true", help="the whole registry (clinicaltrials_gov only)")
    fetch.add_argument("--limit", type=int)
    fetch.add_argument("--snapshot-date", type=dt.date.fromisoformat, default=dt.date.today())

    run = sub.add_parser("run", help="build the Flag dataset from a snapshot")
    run.add_argument("snapshot")
    run.add_argument("output")

    site_parser = sub.add_parser("site", help="the static dashboard")
    site_sub = site_parser.add_subparsers(dest="site_command", required=True)
    build = site_sub.add_parser("build", help="build the static site from a Flag dataset")
    build.add_argument("dataset")
    build.add_argument("output", help="a new or empty directory")
    build.add_argument("--hand-checks", default=content.HAND_CHECKS_FILE, help="JSON file (see site/content)")
    build.add_argument("--corrections", default=content.CORRECTIONS_FILE, help="JSON file (see site/content)")

    build.add_argument(
        "--only-hand-checked", action="store_true",
        help="leave out Flags without a published hand-check, as the public site must",
    )

    args = parser.parse_args(argv)
    if args.command == "fetch":
        source = SOURCES[args.registry]()
        if args.all:
            if not hasattr(source, "fetch_all"):
                parser.error(f"--all is not supported for {args.registry}")
            payloads = source.fetch_all(args.limit)
        elif args.ids:
            payloads = source.fetch_by_ids(args.ids)
        else:
            payloads = source.fetch_by_query(args.query, args.limit)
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
    elif args.command == "site":
        n = site.run(
            args.dataset, args.output, hand_checks=args.hand_checks, corrections=args.corrections,
            only_hand_checked=args.only_hand_checked,
        )
        print(f"{n} record pages -> {args.output}")
    else:
        data = pipeline.run(args.snapshot, args.output)
        print(f"{len(data['records'])} records, {len(data['flags'])} flags -> {args.output}")
    return 0
