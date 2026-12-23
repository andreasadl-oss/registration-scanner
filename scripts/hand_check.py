"""Hand-check (issue #17): draw a random sample of flagged records per Flag, and count the outcomes.

    PYTHONPATH=src python3 scripts/hand_check.py draw flags.json data/hand-checks/2026-12-23
    PYTHONPATH=src python3 scripts/hand_check.py tally data/hand-checks/2026-12-23

`draw` writes one CSV per Flag rule: up to 50 Flags (all of them when there are fewer), with the
Flag's statement, links to the source records, and empty `outcome` and `note` columns. A person
opens each source and fills in `outcome`: "real anomaly", "data error" or "can't tell"
(GLOSSARY.md, Hand-check). The files are public: no names and no personal data in `note`.

Retrospective Registration is drawn from the Flags the list shows by default (interventional, not
Pre-mandate Studies), and each registry gets its own file, because the start dates of the
registries mean different things (docs/registries.md).

Start-date Conflict Flags between records of an Unresolved Group are left out: ADR 0003 ends them.

The sample is reproducible: Flags are ordered by a hash of the seed, the rule and the record IDs,
and the first ones are taken. The same dataset and seed always give the same sample.

`tally` prints the counts for `src/registration_scanner/site/content/hand_checks.json`. It refuses a
file with an empty or unknown outcome.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from registration_scanner.flags import retrospective_registration, start_date_conflict

OUTCOMES = {"real anomaly": "real_anomaly", "data error": "data_error", "can't tell": "cannot_tell"}
COLUMNS = ["n", "id", "source", "linked_id", "linked_source", "statement", "outcome", "note"]


def stratum(flag: dict) -> str | None:
    """The file a Flag is sampled for, or None if it is not sampled."""
    if flag["rule"] != retrospective_registration.RULE:
        return flag["rule"]
    if not flag["shown_by_default"] or flag["pre_mandate_study"]:
        return None
    return f"{flag['rule']}.{flag['records'][0]['registry']}"


def unresolved(links: list[dict]) -> set[tuple[str, str]]:
    """The records in Unresolved Groups: joined by Links, with one registry more than once (ADR 0003)."""
    group: dict[tuple[str, str], set] = {}
    for link in links:
        a, b = ((link[end]["registry"], link[end]["id"]) for end in ("source", "target"))
        merged = group.get(a, {a}) | group.get(b, {b})
        group.update(dict.fromkeys(merged, merged))
    return {key for key, members in group.items() if len({registry for registry, _ in members}) < len(members)}


def order(flag: dict, seed: str) -> str:
    # The description tells apart two Flags of one rule on one record.
    ids = [seed, flag["rule"], *(r["id"] for r in flag["records"]), flag["description"]]
    return hashlib.sha256("|".join(ids).encode()).hexdigest()


def draw(dataset: Path, out: Path, size: int, seed: str) -> None:
    data = json.loads(dataset.read_text(encoding="utf-8"))
    urls = {(r["registry"], r["id"]): r["url"] for r in data["records"]}
    strata: dict[str, list[dict]] = {}
    in_unresolved = unresolved(data["links"])
    for flag in data["flags"]:
        if flag["rule"] == start_date_conflict.RULE and any(
            (r["registry"], r["id"]) in in_unresolved for r in flag["records"]
        ):
            continue
        if name := stratum(flag):
            strata.setdefault(name, []).append(flag)
    out.mkdir(parents=True)  # never over a sample someone may have filled in
    summary = {"snapshot_date": data["snapshot_date"], "seed": seed, "files": {}}
    for name, flags in sorted(strata.items()):
        sample = sorted(flags, key=lambda f: order(f, seed))[:size]
        summary["files"][f"{name}.csv"] = {"flags_sampled_from": len(flags), "sampled": len(sample)}
        with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(COLUMNS)
            for n, flag in enumerate(sample, start=1):
                refs = [(r["id"], urls[r["registry"], r["id"]]) for r in flag["records"]]
                first, second = (*refs, ("", ""))[:2]
                writer.writerow([n, *first, *second, flag["description"], "", ""])
        print(f"{name}: {len(sample)} of {len(flags)}")
    (out / "sample.json").write_text(json.dumps(summary, indent=2) + "\n")


def tally(folder: Path) -> None:
    for path in sorted(folder.glob("*.csv")):
        with path.open(newline="", encoding="utf-8-sig") as f:
            outcomes = [row["outcome"].strip().lower().replace("\u2019", "'") for row in csv.DictReader(f)]
        if wrong := [n for n, o in enumerate(outcomes, start=1) if o not in OUTCOMES]:
            print(f"{path.name}: not finished, no valid outcome in rows {', '.join(map(str, wrong))}")
            continue
        counts = Counter(OUTCOMES[o] for o in outcomes)
        print(path.name, json.dumps({"sample_size": len(outcomes), **{k: counts[k] for k in OUTCOMES.values()}}))


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("draw")
    p.add_argument("dataset", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--size", type=int, default=50)
    p.add_argument("--seed", default="17")
    p = sub.add_parser("tally")
    p.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.command == "draw":
        draw(args.dataset, args.out, args.size, args.seed)
    else:
        tally(args.folder)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
