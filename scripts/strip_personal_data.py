"""Remove personal and contact data from stored registry payloads, in place.

    PYTHONPATH=src python3 scripts/strip_personal_data.py <dir> [<dir> ...] [--check]

Each <dir> is searched recursively: every `clinicaltrials_gov/*.json`, `ctis/*.json`, `drks/*.json`,
`eudract/*.json` and `isrctn/*.json` payload goes through `registration_scanner.personal_data.strip` (the removed fields are listed
there and in data/README.md), and every spike `eudract_results.json` (EudraCT number ->
results excerpt) has its `trialInformation` stripped the same way. A file is rewritten only when
something was removed, in the format the snapshot writer uses (payloads: indent 2, sorted keys;
eudract_results.json: indent 1, key order kept), so the step is deterministic and stripping twice
changes nothing.

`sources.store` already strips payloads as they are fetched; this script is for snapshots and
fixtures recorded before that, and as a check:
`--check` changes nothing and exits 1 if any file still holds data that would be removed.

This is how the 2026-12-20 spike snapshot and the real-payload fixtures were stripped:

    tar -xzf data/snapshots/spike-2026-12-20.tar.gz -C <scratch>
    PYTHONPATH=src python3 scripts/strip_personal_data.py <scratch>/spike-2026-12-20 tests/fixtures
    cp data/README.md <scratch>/spike-2026-12-20/NOTICE.md
    python3 scripts/pack_snapshot.py <scratch>/spike-2026-12-20 data/snapshots/spike-2026-12-20.tar.gz
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from registration_scanner.personal_data import CTGOV, CTIS, DRKS, EUDRACT, ISRCTN, strip, strip_results_xml

RESULTS_FILE = "eudract_results.json"


def strip_results_file(stored: dict) -> dict:
    """The spike's `eudract_results.json` with every results excerpt stripped."""
    out = {}
    for number, entry in stored.items():
        entry = dict(entry)
        if isinstance(entry.get("trialInformation"), str):
            entry["trialInformation"] = strip_results_xml(entry["trialInformation"])
        out[number] = entry
    return out


def targets(root: Path):
    """(path, strip function, json.dumps keyword arguments) for every stored payload under root."""
    for registry in (CTGOV, CTIS, DRKS, EUDRACT, ISRCTN):
        for path in sorted(root.rglob(f"{registry}/*.json")):
            yield path, (lambda p, r=registry: strip(r, p)), {"indent": 2, "sort_keys": True}
    for path in sorted(root.rglob(RESULTS_FILE)):
        yield path, strip_results_file, {"indent": 1}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dirs", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 if anything would be removed")
    args = parser.parse_args()
    seen = changed = 0
    for root in args.dirs:
        for path, strip_fn, dump_kwargs in targets(root):
            seen += 1
            original = json.loads(path.read_text(encoding="utf-8"))
            stripped = strip_fn(original)
            if stripped == original:
                continue
            changed += 1
            print(f"{'would strip' if args.check else 'stripped'} {path}", file=sys.stderr)
            if not args.check:
                path.write_text(json.dumps(stripped, **dump_kwargs), encoding="utf-8")
    print(f"{seen} files, {changed} {'to strip' if args.check else 'stripped'}", file=sys.stderr)
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
