"""Dated snapshots of raw registry payloads on disk.

Layout:

    <snapshot>/manifest.json                {"snapshot_date": "YYYY-MM-DD", "sources": {<registry>: {...}}}
    <snapshot>/<registry>/<record id>.json  raw payload exactly as the registry returned it

Registry sources write snapshots; the pipeline only reads them.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

MANIFEST = "manifest.json"


@dataclass(frozen=True)
class Snapshot:
    root: Path
    snapshot_date: dt.date
    sources: dict

    @classmethod
    def open(cls, root: Path | str) -> "Snapshot":
        root = Path(root)
        manifest = json.loads((root / MANIFEST).read_text())
        return cls(
            root=root,
            snapshot_date=dt.date.fromisoformat(manifest["snapshot_date"]),
            sources=manifest.get("sources", {}),
        )

    def registries(self) -> list[str]:
        return sorted(p.name for p in self.root.iterdir() if p.is_dir())

    def payloads(self, registry: str) -> Iterator[dict]:
        for path in sorted((self.root / registry).glob("*.json")):
            yield json.loads(path.read_text())


def write_payloads(
    root: Path | str,
    registry: str,
    payloads: Iterable[tuple[str, dict]],
    snapshot_date: dt.date,
    source_info: dict | None = None,
) -> int:
    """Store (record id, raw payload) pairs in a snapshot and record the source in its manifest."""
    root = Path(root)
    target = root / registry
    target.mkdir(parents=True, exist_ok=True)
    count = 0
    for record_id, payload in payloads:
        (target / f"{record_id}.json").write_text(json.dumps(payload, indent=2, sort_keys=True))
        count += 1

    manifest_path = root / MANIFEST
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest["snapshot_date"] = snapshot_date.isoformat()
    manifest.setdefault("sources", {})[registry] = {
        **(source_info or {}),
        "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "records": len(list(target.glob("*.json"))),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True))
    return count
