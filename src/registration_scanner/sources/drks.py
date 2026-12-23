"""German Clinical Trials Register (DRKS) source. Fetches record pages; nothing else.

1. Record page, in English: `trial/{DRKS-ID}`. An unknown ID redirects to an
   error page (HTTP 200) saying "No study data for the given DRKS ID".
2. Search: a JSF form at the search start page, posted with its view state; the
   results page has 10 records and a "Show next page" button to post in turn.

DRKS also offers each record as JSON, but only behind an "I accept the terms of
use" box. This source does not tick it: accepting terms is for a person to do.
The record page shows the same fields without it.

Payload per DRKS-ID, stored as `drks/<DRKS-ID>.json`:

    {"drks_id": "DRKS00000001", "html": "<the page's <main> element>"}

`personal_data.strip` reduces `html` to the sections the pipeline reads before
it is stored.

Not exercised by the test suite. Checked against the live register on 2026-12-23
(issue #20).
"""

from __future__ import annotations

import functools
import html
import http.cookiejar
import re
import urllib.parse
import urllib.request
from typing import Callable, Iterable, Iterator

from .base import Fetched, http_get

BASE = "https://drks.de/search/en"

HttpRequest = Callable[..., "bytes | None"]  # (url, data=None for GET, form bytes for POST)

_MAIN = re.compile(r"<main\b.*?</main>", re.DOTALL)
_NOT_FOUND = "No study data for the given DRKS ID"
_PAGE_ID = re.compile(r"<dt>DRKS-ID:</dt>\s*<dd>\s*(DRKS\d{8})\s*</dd>")
_RESULT_ID = re.compile(r'href="[^"]*/trial/(DRKS\d{8})/details')
_VIEW_STATE = re.compile(r'<input\b[^>]*name="jakarta\.faces\.ViewState"[^>]*\bvalue="([^"]*)"')
_NAME = re.compile(r'\bname="([^"]*)"')
_SEARCH_BOX = re.compile(r'<input\b[^>]*placeholder="Study search"[^>]*>')
_SEARCH_BUTTON = re.compile(r'<button\b[^>]*aria-label="Search"[^>]*>')
_NEXT_BUTTON = re.compile(r'<button\b(?![^>]*\bdisabled)[^>]*aria-label="Show next page"[^>]*>')
_SELECT = re.compile(r'<select\b([^>]*)>(.*?)</select>', re.DOTALL)
_SELECTED = re.compile(r'<option\b[^>]*\bvalue="([^"]*)"[^>]*\bselected\b')


def _cookie_http() -> HttpRequest:
    """`http_get` with a cookie jar: the search keeps its state in a session."""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    return functools.partial(http_get, opener=opener)


def _find(pattern: re.Pattern, page: str, what: str) -> re.Match:
    m = pattern.search(page)
    if m is None:
        raise LookupError(f"DRKS page has no {what}; its layout may have changed")
    return m


def _name(tag: str) -> str:
    return html.unescape(_NAME.search(tag).group(1))


def _selected_options(page: str) -> dict[str, str]:
    """The page's drop-downs (page size, order) as a browser submits them; the register
    answers with an error page without them."""
    return {
        _name(attributes): html.unescape(m.group(1))
        for attributes, options in _SELECT.findall(page)
        if (m := _SELECTED.search(options))
    }


class DRKSSource:
    name = "drks"

    def __init__(self, http_request: HttpRequest | None = None, base: str = BASE):
        self._request = http_request or _cookie_http()
        self._base = base

    def source_info(self) -> dict:
        return {"base": self._base}

    def _page(self, url: str, form: dict[str, str] | None = None) -> str:
        body = self._request(url, data=urllib.parse.urlencode(form).encode() if form else None)
        if body is None:
            raise LookupError(f"{url} answered HTTP 404")
        return body.decode("utf-8")

    def _payload(self, drks_id: str) -> dict | None:
        page = self._page(f"{self._base}/trial/{urllib.parse.quote(drks_id)}")
        if _NOT_FOUND in page:
            return None
        main = _find(_MAIN, page, "<main> element").group(0)
        found = _find(_PAGE_ID, main, "DRKS-ID field").group(1)
        if found != drks_id:
            raise LookupError(f"asked DRKS for {drks_id} but got {found}")
        return {"drks_id": drks_id, "html": main}

    def _search(self, query: str, limit: int | None) -> list[str]:
        """IDs of the matching records, in the register's order (best match first)."""
        page = self._page(self._base)
        form = {
            "searchForm": "searchForm",
            _name(_find(_SEARCH_BOX, page, "search box").group(0)): query,
            _name(_find(_SEARCH_BUTTON, page, "search button").group(0)): "",
            "jakarta.faces.ViewState": html.unescape(_find(_VIEW_STATE, page, "view state").group(1)),
        }
        page = self._page(self._base, form)
        ids: dict[str, None] = {}
        while True:
            new = dict.fromkeys(i for i in _RESULT_ID.findall(page) if i not in ids)
            if not new and ids:
                raise LookupError("a further page of DRKS search results lists no new records")
            ids.update(new)
            button = _NEXT_BUTTON.search(page)
            if button is None or (limit is not None and len(ids) >= limit):
                return list(ids)[:limit]
            form = {
                "resultForm": "resultForm",
                **_selected_options(page),
                _name(button.group(0)): "",
                "jakarta.faces.ViewState": html.unescape(_find(_VIEW_STATE, page, "view state").group(1)),
            }
            page = self._page(f"{self._base}/results", form)

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        for drks_id in ids:
            yield drks_id, self._payload(drks_id)

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """`query` is the register's search term, e.g. 'leukemia'."""
        # The whole search first: its pages live in the session, which record pages also use.
        for drks_id in self._search(query, limit):
            payload = self._payload(drks_id)
            if payload is not None:
                yield drks_id, payload
