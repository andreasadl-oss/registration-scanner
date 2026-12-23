"""The pipeline: snapshot of raw registry payloads in -> derived Flag dataset out.

This is the seam the tests use. Fetching (sources/) and rendering are thin
shells around it.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import dataset, linker
from .flags import FlagContext, evaluate
from .normaliser import normalise_snapshot
from .snapshot import Snapshot


def build_dataset(snapshot_dir: Path | str) -> dict:
    snapshot = Snapshot.open(snapshot_dir)
    records = normalise_snapshot(snapshot)
    links = linker.link(records)
    flags = evaluate(FlagContext(records=records, links=links, snapshot_date=snapshot.snapshot_date))
    return dataset.build(snapshot, records, links, flags)


def run(snapshot_dir: Path | str, output_path: Path | str) -> dict:
    """Build the Flag dataset from a snapshot and write it to `output_path` as JSON."""
    data = build_dataset(snapshot_dir)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return data
