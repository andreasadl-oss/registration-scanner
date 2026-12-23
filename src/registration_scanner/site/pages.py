"""The site's top-level pages. This list is the one place that defines the nav."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment


@dataclass(frozen=True)
class SitePage:
    path: str  # served path, and the template of the same name
    label: str  # its text in the nav


PAGES = [
    SitePage("index.html", "Flagged records"),
]

# Further nav links that are not pages of their own.
NAV = [
    *((page.path, page.label) for page in PAGES),
    ("index.html#lookup", "Look up an ID"),
    ("data/flags.json", "Download"),
]


def write(env: Environment, out: Path) -> None:
    for page in PAGES:
        (out / page.path).write_text(env.get_template(page.path).render(root=""), encoding="utf-8")
