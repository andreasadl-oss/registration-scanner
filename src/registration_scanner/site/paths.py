"""Where record pages live. static/common.js has the same rule: keep them in step."""

from __future__ import annotations

import re

_UNSAFE = re.compile(r"[^A-Za-z0-9_-]")


def slug(text: str) -> str:
    """`text` as one safe path segment. IDs are registry text and may hold slashes or dots."""
    return _UNSAFE.sub(lambda m: f"~{ord(m.group()):x}~", text)


def record_path(ref: dict) -> str:
    """The page of a record (anything with `registry` and `id`), relative to the site root."""
    return f"records/{slug(ref['registry'])}/{slug(ref['id'])}.html"
