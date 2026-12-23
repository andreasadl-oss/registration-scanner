"""Add a random sample of the EudraCT records named on ClinicalTrials.gov to a snapshot.

    PYTHONPATH=src python3 scripts/fetch_linked_eudract.py SNAPSHOT --n 900 [--minutes 100] [--seed 17]

The frame is every EudraCT number in a ClinicalTrials.gov secondary ID typed EUDRACT_NUMBER, without
the CTIS series (see spike_fetch.py). It is shuffled with a fixed seed and fetched in that order, so
wherever the fetch stops, what is stored is a random sample of the frame. Run it again to go on.

`eudract_sample.json` in the snapshot keeps the order, the seed, and the numbers the register does
not hold, so the sample can be re-drawn and the fetch resumed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import random
import time
from pathlib import Path

from registration_scanner.sources import store
from registration_scanner.sources.eudract import EudraCTSource
from spike_fetch import eligible, eudract_numbers, frame

BATCH = 10


def draw(seed: int) -> dict:
    numbers = {n for row in frame() if eligible(row) for t in row["eudract_typed_ids"] for n in eudract_numbers(t)}
    order = sorted(n for n in numbers if int(n.split("-")[1]) < 500000)
    random.Random(seed).shuffle(order)
    return {"seed": seed, "frame_size": len(order), "not_in_register": [], "order": order}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--n", type=int, default=900, help="EudraCT numbers to try")
    parser.add_argument("--minutes", type=float, default=100)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--snapshot-date", type=dt.date.fromisoformat, default=dt.date.today())
    args = parser.parse_args()
    args.snapshot.mkdir(parents=True, exist_ok=True)

    state_file = args.snapshot / "eudract_sample.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else draw(args.seed)
    state_file.write_text(json.dumps(state))

    source, stop = EudraCTSource(), time.monotonic() + args.minutes * 60
    stored = {p.stem for p in (args.snapshot / source.name).glob("*.json")}
    todo = [n for n in state["order"][: args.n] if n not in stored and n not in state["not_in_register"]]
    failed: list[str] = []
    for i in range(0, len(todo), BATCH):
        if time.monotonic() > stop:
            break
        fetched = []
        for number in todo[i : i + BATCH]:
            try:
                fetched += source.fetch_by_ids([number])
            except (OSError, http.client.HTTPException, LookupError) as error:
                failed.append(number)  # not stored, so the next run tries it again
                print(f"{number} failed: {error}", flush=True)
        store(source, fetched, args.snapshot, args.snapshot_date)
        state["not_in_register"] += [n for n, payload in fetched if payload is None]
        state_file.write_text(json.dumps(state))
        print(f"{min(i + BATCH, len(todo))}/{len(todo)}, {len(state['not_in_register'])} not in the register, {len(failed)} failed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
