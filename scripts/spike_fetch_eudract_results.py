"""Spike (issue #11), measurement only: EudraCT results' actual recruitment start dates.

    PYTHONPATH=src python3 scripts/spike_fetch_eudract_results.py data/snapshots/spike-2026-12-20

For every EudraCT trial in the snapshot, downloads the register's results archive
(`rest/download/result/zip/xml/{EUDRACT}`, a zip of the results XML plus any PDFs) and keeps
only the `<trialInformation>` element of the latest results XML, verbatim, in
`<snapshot>/eudract_results.json` (a file, not a registry directory, so the pipeline ignores it).
That element holds `recruitmentStartDate` ("Actual start date of recruitment") when the sponsor
gave one. Not used by the pipeline or any Flag rule.
"""

from __future__ import annotations

import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from registration_scanner.sources.base import REQUEST_DELAY, USER_AGENT
from registration_scanner.sources.eudract import BASE

_TRIAL_INFO = re.compile(r"<trialInformation>.*?</trialInformation>", re.DOTALL)
_VERSION = re.compile(r" v(\d+) - Results\.xml$")


def fetch(number: str) -> dict:
    time.sleep(REQUEST_DELAY)
    req = urllib.request.Request(f"{BASE}/rest/download/result/zip/xml/{number}", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        return {"file": None, "trialInformation": None, "http_status": e.code}
    try:
        archive = zipfile.ZipFile(io.BytesIO(body))
    except zipfile.BadZipFile:
        return {"file": None, "trialInformation": None, "bytes": len(body)}
    xmls = [n for n in archive.namelist() if _VERSION.search(n)]
    if not xmls:
        return {"file": None, "trialInformation": None, "bytes": len(body)}
    latest = max(xmls, key=lambda n: int(_VERSION.search(n).group(1)))
    text = archive.read(latest).decode("utf-8")
    m = _TRIAL_INFO.search(text)
    return {"file": latest, "trialInformation": m.group(0) if m else None, "bytes": len(body)}


def main() -> int:
    root = Path(sys.argv[1])
    numbers = sorted(p.stem for p in (root / "eudract").glob("*.json"))
    out = {}
    for i, number in enumerate(numbers, 1):
        out[number] = fetch(number)
        print(f"results {i}/{len(numbers)} {number} {out[number]['file']}", file=sys.stderr)
    (root / "eudract_results.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
