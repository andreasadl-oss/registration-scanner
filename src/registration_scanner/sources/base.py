"""The common registry-source interface.

A registry source fetches raw payloads from one registry and stores them in a
dated snapshot. It holds no parsing or Flag logic: turning payloads into
Registry Records is the normaliser's job, and Flags are the Flag engine's.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Iterable, Iterator, Protocol

from ..snapshot import write_payloads

#: Sent with every registry request: a generic, descriptive client name.
USER_AGENT = "registration-scanner/0.1 (registry metadata research tool)"
#: Seconds to wait between requests to the same registry, to stay polite.
REQUEST_DELAY = 1.0


class RegistrySource(Protocol):
    #: Directory name in the snapshot and `registry` value of its Registry Records.
    name: str

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[tuple[str, dict]]:
        """Yield (record id, raw payload) for each requested record."""
        ...

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """Yield (record id, raw payload) for each record matching a registry search."""
        ...

    def source_info(self) -> dict:
        """Provenance stored in the snapshot manifest (API base URL, etc.)."""
        ...


def store(
    source: RegistrySource,
    payloads: Iterable[tuple[str, dict]],
    snapshot_dir: Path | str,
    snapshot_date: dt.date | None = None,
) -> int:
    """Write fetched payloads from `source` into a dated snapshot."""
    return write_payloads(
        snapshot_dir,
        source.name,
        payloads,
        snapshot_date or dt.date.today(),
        source.source_info(),
    )
