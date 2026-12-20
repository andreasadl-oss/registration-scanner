"""Linker: Links between Registry Records from explicit ID references only.

Stub until EudraCT records exist (#8). It never matches by similarity.
"""

from __future__ import annotations

from dataclasses import dataclass

from .records import RegistryRecord


@dataclass(frozen=True)
class Link:
    source: RegistryRecord  # the record that lists the reference
    target: RegistryRecord  # the record it refers to
    via: str  # the referencing field value, e.g. the secondary ID


def link(records: list[RegistryRecord]) -> list[Link]:
    return []
