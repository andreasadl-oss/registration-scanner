"""How the site tests read a built page: its visible text, links and scripts."""

from collections import defaultdict
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

_VOID = {"meta", "link", "input", "br", "img", "hr"}


@dataclass
class Part:
    """The text and links of a page, or of one element of it."""

    _data: list[str] = field(default_factory=list)
    links: list[str | None] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(" ".join(self._data).split())


class Page(HTMLParser):
    """A page as a browser would see it, whole (`text`, `links`) and per element with an id."""

    def __init__(self, path: Path):
        super().__init__()
        self.scripts: list[str | None] = []
        self.parts: dict[str | None, Part] = defaultdict(Part)  # None: the whole page
        self._open: list[str | None] = []
        self.feed(path.read_text(encoding="utf-8"))
        self.parts.default_factory = None  # an unknown id is a KeyError

    @property
    def text(self) -> str:
        return self.parts[None].text

    @property
    def links(self) -> list[str | None]:
        return self.parts[None].links

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag not in _VOID:
            self._open.append(attrs.get("id"))
        for part in self._current():
            if tag == "a":
                part.links.append(attrs.get("href"))
        if tag == "script":
            self.scripts.append(attrs.get("src"))

    def handle_endtag(self, tag):
        self._open.pop()

    def handle_data(self, data):
        for part in self._current():
            part._data.append(data)

    def _current(self) -> list[Part]:
        return [self.parts[id] for id in {None, *self._open}]
