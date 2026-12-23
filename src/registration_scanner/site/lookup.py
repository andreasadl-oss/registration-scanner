"""lookup/<shard>.json: every record ID in the snapshot, split so a lookup loads one small file.

    {<registry>: {"page": [ids with a record page], "no_flag": [ids with nothing to show]}}

static/lookup.js picks the shard with the same normalisation and hash: keep them in
step. It first finds the IDs in the typed text as ../linker.py does (common.js). The number of shards is fixed, and all are written, so a missing file is
always an error and never "not in the snapshot".
"""

from __future__ import annotations

import re

from ..linker import without_ctis_version
from .record_page import key

SHARDS = 256
_DASHES = re.compile(r"[\u2010-\u2015\u2212]")


def normalise(record_id: str) -> str:
    """The form in which IDs are compared: no spaces, plain dashes, upper case, no CTIS version suffix."""
    return without_ctis_version(_DASHES.sub("-", re.sub(r"\s+", "", record_id)).upper())


def shard(record_id: str) -> str:
    """Two hex digits: the low byte of the 32-bit FNV-1a hash of the normalised ID."""
    h = 0x811C9DC5
    for byte in normalise(record_id).encode():
        h = ((h ^ byte) * 0x01000193) & 0xFFFFFFFF
    return f"{h % SHARDS:02x}"


def lookup_shards(records: list[dict], with_page: set[tuple[str, str]]) -> dict[str, dict]:
    shards: dict[str, dict] = {f"{n:02x}": {} for n in range(SHARDS)}
    for r in records:
        registry = shards[shard(r["id"])].setdefault(r["registry"], {"page": [], "no_flag": []})
        registry["page" if key(r) in with_page else "no_flag"].append(r["id"])
    return shards
