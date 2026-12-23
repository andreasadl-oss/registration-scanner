"""Spike (issue #11, #24): add the EudraCT results download to every EudraCT payload in a snapshot.

    PYTHONPATH=src python3 scripts/spike_fetch_eudract_results.py <snapshot>
    PYTHONPATH=src python3 scripts/spike_fetch_eudract_results.py <snapshot> --from <snapshot>/eudract_results.json

For every EudraCT payload in the snapshot, sets `results` with `EudraCTSource.fetch_results` (see
sources/eudract.py): the `<trialInformation>` element of the latest results XML, or null when the
register answers 404. Payloads fetched with the current `EudraCTSource` already carry it.
Personal and contact data are removed before writing (`personal_data.strip`).

With `--from`, no request is made: the excerpts come from an `eudract_results.json` written by the
first version of this script (2026-12-20 spike snapshot), keyed by EudraCT number, with
`http_status: 404` where no results exist. That is how the spike snapshot is brought up to date.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from registration_scanner.personal_data import strip
from registration_scanner.sources.eudract import EudraCTSource


def from_json(stored: dict) -> dict | None:
    if stored.get("http_status") == 404:
        return None
    return {"file": stored.get("file"), "trialInformation": stored.get("trialInformation")}


def main() -> int:
    root = Path(sys.argv[1])
    stored = json.loads(Path(sys.argv[3]).read_text()) if sys.argv[2:3] == ["--from"] else None
    paths = sorted((root / "eudract").glob("*.json"))
    source = EudraCTSource() if stored is None else None
    for i, path in enumerate(paths, 1):
        payload = json.loads(path.read_text())
        number = payload["eudract_number"]
        payload["results"] = from_json(stored[number]) if source is None else source.fetch_results(number)
        payload = strip(EudraCTSource.name, payload)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True))
        print(f"results {i}/{len(paths)} {number} {(payload['results'] or {}).get('file')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
