"""Linker: Links between Registry Records from explicit ID references only.

A Link is made when a record's secondary ID names another registry's ID of a
record in the same snapshot: a ClinicalTrials.gov secondary ID naming a
EudraCT number, or a EudraCT protocol's A.5.2 naming an NCT number and A.5.1
an ISRCTN, or a CTIS record's EudraCT number from before its transition. IDs are
free text in the registries ("EudraCT 2018-000412-31", en dashes, a country
suffix), so each secondary ID is scanned for a well-formed ID. There is no
matching by similarity (titles, sponsors, dates): that would be a Possible
Match, which this module never produces.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .records import RegistryRecord


@dataclass(frozen=True)
class Link:
    source: RegistryRecord  # the record that lists the reference
    target: RegistryRecord  # the record it refers to
    via: str  # the referencing field value, e.g. the secondary ID


_DASHES = re.compile(r"[\u2010-\u2015\u2212]")
# EudraCT numbers (YYYY-NNNNNN-CC); the lookarounds exclude longer numbers. CTIS numbers have the
# same form plus a version suffix ("-00", "-01" when resubmitted) that is often left out; their
# middle part starts with 5, which no EudraCT number's does.
_EUDRACT = re.compile(r"(?<![\d-])((?:19|20)\d{2}-[0-46-9]\d{5}-\d{2})(?!-?\d)")
_CTIS = re.compile(r"(?<![\d-])(20\d{2}-5\d{5}-\d{2})(?:-\d{2})?(?!-?\d)")
_NCT = re.compile(r"\bNCT\d{8}\b", re.IGNORECASE)
_DRKS = re.compile(r"\bDRKS(?:[\s-]*ID)?[\s:-]*(\d{8})\b", re.IGNORECASE)
_ISRCTN = re.compile(r"\bISRCTN[\s:-]*(\d{8})\b", re.IGNORECASE)
# The number alone, as some EudraCT protocols give it in A.5.1 (seen live: "39058880").
_BARE_ISRCTN = re.compile(r"(?<![\w-])\d{8}(?![\w-])")


def referenced_ids(text: str, label: str | None = None) -> set[str]:
    """Registry IDs named in a free-text identifier field, in canonical form.

    A number without its prefix is read as an ISRCTN only when `label`, the
    registry's own label for the field, says ISRCTN. A CTIS number is given
    without its version suffix: every version is the same trial.
    """
    text = _DASHES.sub("-", text)
    isrctn = _ISRCTN.findall(text)
    if "isrctn" in (label or "").lower():
        isrctn += _BARE_ISRCTN.findall(text)
    return (
        set(_EUDRACT.findall(text))
        | set(_CTIS.findall(text))
        | {m.upper() for m in _NCT.findall(text)}
        | {f"DRKS{number}" for number in _DRKS.findall(text)}
        | {f"ISRCTN{number}" for number in isrctn}
    )


def without_ctis_version(registry_id: str) -> str:
    """A registry ID as `referenced_ids` gives it: a CTIS number loses its version suffix."""
    return _CTIS.sub(r"\1", registry_id)


def is_eudract_number(registry_id: str) -> bool:
    """Whether a canonical registry ID is a EudraCT number (a CTIS number has the same form)."""
    return _EUDRACT.fullmatch(registry_id) is not None


def link(records: list[RegistryRecord]) -> list[Link]:
    by_id: dict[str, list[RegistryRecord]] = {}
    for r in records:
        by_id.setdefault(without_ctis_version(r.id), []).append(r)
    links = []
    for source in records:
        # A record can give the same reference in two fields; that is one Link.
        seen: set[tuple[str, str]] = set()
        for secondary in source.secondary_ids:
            for ref in sorted(referenced_ids(secondary.id, secondary.type)):
                if (ref, secondary.id) in seen:
                    continue
                seen.add((ref, secondary.id))
                for target in by_id.get(ref, ()):
                    if target.registry != source.registry:
                        links.append(Link(source=source, target=target, via=secondary.id))
    return links
