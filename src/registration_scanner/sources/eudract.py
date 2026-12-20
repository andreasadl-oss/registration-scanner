"""EU Clinical Trials Register (EudraCT) source. Fetches raw protocol texts; nothing else.

Follows ctrdata's EUCTR access (R/ctrLoadQueryIntoDbEuctr.R):

1. Summary text for a search, 20 trials per page:
   `rest/download/summary?query=...&page=N&mode=current_page`.
   Each trial's block has an `EudraCT Number: ...` line and a
   `Trial protocol: DE(Completed) FR(Ongoing) Outside EU/EEA ...` line naming
   the countries that hold a protocol record.
2. Full protocol text for one trial in one country:
   `rest/download/trial/{EUDRACT}/{CC}` (`3rd` for third countries).

Unlike ctrdata's default (one preferred country), every country is kept,
because the normaliser takes the earliest date across countries.

Payload per EudraCT number, stored as `eudract/<number>.json`:

    {"eudract_number": "...", "protocols": {"DE": "<text as downloaded>", ...}}

A number the register does not hold (no summary hit, e.g. a CTIS number or a
non-public adult phase 1 trial) yields no payload, so no empty Registry Record
is made for it; `not_found` lists such numbers after a fetch.

Not exercised by the test suite. Checked against the live register on
2026-12-20 (issue #11): downloads are UTF-8 text with CRLF line ends, the
summary lines are "EudraCT Number:          <n>" and
"Trial protocol:          DE(Completed) GB(GB - no longer in EU/EEA) ...".
"""

from __future__ import annotations

import http.cookiejar
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Iterable, Iterator

from .base import REQUEST_DELAY, USER_AGENT

BASE = "https://www.clinicaltrialsregister.eu/ctr-search"
PAGE_SIZE = 20  # fixed by the register

HttpGetText = Callable[[str], str]

_SUMMARY_LINE = re.compile(r"^(EudraCT Number: .+|Trial protocol: .+)$", re.MULTILINE)
_NUMBER = re.compile(r"\d{4}-\d{6}-\d{2}")
_COUNTRY = re.compile(r"\b([A-Z]{2})\(")


def _cookie_http_get() -> HttpGetText:
    # The register sets a session cookie on the first request; ctrdata keeps a cookie file.
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )

    def get(url: str, attempts: int = 3) -> str:
        for attempt in range(1, attempts + 1):
            time.sleep(REQUEST_DELAY * attempt)
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            try:
                with opener.open(req, timeout=120) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except (urllib.error.URLError, TimeoutError):
                if attempt == attempts:
                    raise
        raise AssertionError("unreachable")

    return get


def parse_summary(text: str) -> list[tuple[str, list[str]]]:
    """(EudraCT number, country codes) for each trial in a summary download."""
    trials: list[tuple[str, list[str]]] = []
    for line in _SUMMARY_LINE.findall(text):
        if line.startswith("EudraCT Number"):
            m = _NUMBER.search(line)
            if m:
                trials.append((m.group(0), []))
        elif trials:
            countries = _COUNTRY.findall(line)
            if "Outside EU/EEA" in line:
                countries.append("3rd")
            trials[-1][1].extend(countries)
    return trials


class EudraCTSource:
    name = "eudract"

    def __init__(self, http_get: HttpGetText | None = None, base: str = BASE):
        self._get = http_get or _cookie_http_get()
        self._base = base
        self.not_found: list[str] = []

    def source_info(self) -> dict:
        return {"base": self._base}

    def _summary_page(self, query: str, page: int) -> list[tuple[str, list[str]]]:
        # A bare term becomes query=<term>; a full query string ("query=x&country=de") passes as is.
        terms = query if "=" in query else urllib.parse.urlencode({"query": query})
        url = f"{self._base}/rest/download/summary?{terms}&page={page}&mode=current_page"
        return parse_summary(self._get(url))

    def _payload(self, number: str, countries: list[str]) -> dict:
        protocols = {}
        for cc in dict.fromkeys(countries):
            text = self._get(f"{self._base}/rest/download/trial/{number}/{cc}")
            protocols[cc.upper()] = text
        return {"eudract_number": number, "protocols": protocols}

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[tuple[str, dict]]:
        for number in ids:
            countries = [cc for n, ccs in self._summary_page(number, 1) if n == number for cc in ccs]
            if not countries:
                self.not_found.append(number)
                continue
            yield number, self._payload(number, countries)

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """`query` is the register's search text, e.g. 'cancer' or 'query=cancer&country=de'."""
        seen = 0
        page = 1
        while True:
            trials = self._summary_page(query, page)
            for number, countries in trials:
                if limit is not None and seen >= limit:
                    return
                yield number, self._payload(number, countries)
                seen += 1
            if len(trials) < PAGE_SIZE:
                return
            page += 1
