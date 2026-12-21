"""Spike (issue #11, #24): add the EudraCT results download to every EudraCT payload in a snapshot.

    PYTHONPATH=src python3 scripts/spike_fetch_eudract_results.py <snapshot>
    PYTHONPATH=src python3 scripts/spike_fetch_eudract_results.py <snapshot> --from <snapshot>/eudract_results.json

For every EudraCT payload in the snapshot, sets `results` the way `EudraCTSource` stores it (see
sources/eudract.py): the `<trialInformation>` element of the latest results XML, or null when the
register answers 404. Payloads fetched with the current `EudraCTSource` already carry it.

With `--from`, no request is made: the excerpts come from an `eudract_results.json` written by the
first version of this script (2026-12-20 spike snapshot), keyed by EudraCT number, with
`http_status: 404` where no results exist. That is how the spike snapshot is brought up to date.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from registration_scanner.sources.base import REQUEST_DELAY, USER_AGENT
from registration_scanner.sources.eudract import BASE, results_from_zip


def fetch(number: str) -> dict | None:
    time.sleep(REQUEST_DELAY)
    req = urllib.request.Request(f"{BASE}/rest/download/result/zip/xml/{number}", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return results_from_zip(resp.read())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def from_json(stored: dict) -> dict | None:
    if stored.get("http_status") == 404:
        return None
    return {"file": stored.get("file"), "trialInformation": stored.get("trialInformation")}


def main() -> int:
    root = Path(sys.argv[1])
    stored = json.loads(Path(sys.argv[3]).read_text()) if sys.argv[2:3] == ["--from"] else None
    paths = sorted((root / "eudract").glob("*.json"))
    for i, path in enumerate(paths, 1):
        payload = json.loads(path.read_text())
        number = payload["eudract_number"]
        payload["results"] = from_json(stored[number]) if stored is not None else fetch(number)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True))
        print(f"results {i}/{len(paths)} {number} {(payload['results'] or {}).get('file')}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
