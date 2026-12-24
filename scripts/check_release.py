"""Refuse to publish a build that is incomplete or too large.

    python scripts/check_release.py flags.json SITE_DIR

The fetch can end early, and a renamed registry field reads as a missing date, without either being
an error. Both would publish a site that wrongly shows fewer Flags.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REGISTRY = "clinicaltrials_gov"
#: The registry held 617,293 studies on 2026-12-23 and only grows.
MIN_RECORDS = 610_000
#: Share of records with both a registration and a start date.
MIN_DATED = 0.95
#: GitHub Pages allows 1 GB; this leaves some room.
MAX_SITE_BYTES = 950_000_000


def packed_size(site: Path) -> int:
    """Bytes of the site as the tar file GitHub Pages is given: a 512-byte header per file, and each
    file filled up to 512 bytes. With very many small files that is far more than the files alone."""
    return sum(512 + -(-p.stat().st_size // 512) * 512 for p in site.rglob("*") if p.is_file())


def problems(data: dict, site_bytes: int, min_records: int = MIN_RECORDS) -> list[str]:
    records = [r for r in data["records"] if r["registry"] == REGISTRY]
    dated = sum(1 for r in records if r["registration_date"] and r["start_date"])
    share = dated / len(records) if records else 0
    print(f"{len(records)} {REGISTRY} records, {share:.1%} with both dates; site {site_bytes / 1e6:.0f} MB packed")
    found = []
    if len(records) < min_records:
        found.append(f"only {len(records)} {REGISTRY} records, expected at least {min_records}")
    if share < MIN_DATED:
        found.append(f"only {share:.1%} of records have both dates, expected at least {MIN_DATED:.0%}")
    if site_bytes > MAX_SITE_BYTES:
        found.append(f"the packed site is {site_bytes / 1e6:.0f} MB, over the {MAX_SITE_BYTES / 1e6:.0f} MB limit (#32)")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("site", type=Path)
    args = parser.parse_args(argv)
    found = problems(json.loads(args.dataset.read_text(encoding="utf-8")), packed_size(args.site))
    for problem in found:
        print(f"::error::{problem}")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
