"""Normaliser: raw payloads in a snapshot -> Registry Records in a common shape.

One `normalise(payload) -> RegistryRecord` function per registry, keyed by the
registry's source name (its directory in the snapshot).
"""

from __future__ import annotations

from typing import Callable

from ..records import RegistryRecord
from ..snapshot import Snapshot
from . import clinicaltrials_gov, ctis, drks, eudract, isrctn

NORMALISERS: dict[str, Callable[[dict], RegistryRecord]] = {
    clinicaltrials_gov.REGISTRY: clinicaltrials_gov.normalise,
    ctis.REGISTRY: ctis.normalise,
    drks.REGISTRY: drks.normalise,
    eudract.REGISTRY: eudract.normalise,
    isrctn.REGISTRY: isrctn.normalise,
}


def normalise_snapshot(snapshot: Snapshot) -> list[RegistryRecord]:
    records = []
    for registry in snapshot.registries():
        normalise = NORMALISERS.get(registry)
        if normalise is None:
            raise ValueError(f"No normaliser for registry {registry!r} in snapshot {snapshot.root}")
        records.extend(normalise(p) for p in snapshot.payloads(registry))
    return records
