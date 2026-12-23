"""The site's top-level pages. This list is the one place that defines the nav."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment

from . import download


@dataclass(frozen=True)
class SitePage:
    path: str  # served path, and the template of the same name
    label: str  # its text in the nav


PAGES = [
    SitePage("index.html", "Flagged records"),
    SitePage("methods.html", "Methods"),
    SitePage("coverage.html", "Coverage"),
    SitePage("corrections.html", "Corrections"),
]

# Further nav links that are not pages of their own.
NAV = [
    *((page.path, page.label) for page in PAGES),
    ("index.html#lookup", "Look up an ID"),
    (download.PATH, "Download"),
]


def write(env: Environment, out: Path, variables: dict) -> None:
    """Write every page; `variables` is what the templates can use beside the globals."""
    for page in PAGES:
        html = env.get_template(page.path).render(root="", **variables)
        (out / page.path).write_text(html, encoding="utf-8")
