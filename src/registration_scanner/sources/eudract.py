"""EU Clinical Trials Register (EudraCT) source. Fetches raw protocol texts; nothing else.

Follows ctrdata's EUCTR access (R/ctrLoadQueryIntoDbEuctr.R):

1. Summary text for a search, 20 trials per page:
   `rest/download/summary?query=...&page=N&mode=current_page`.
   Each trial's block has an `EudraCT Number: ...` line and a
   `Trial protocol: DE(Completed) FR(Ongoing) Outside EU/EEA ...` line naming
   the countries that hold a protocol record.
2. Full protocol text for one trial in one country:
   `rest/download/trial/{EUDRACT}/{CC}` (`3rd` for third countries).
3. Results, once per trial: `rest/download/result/zip/xml/{EUDRACT}`, a zip of
   the results XML (one file per results version, "... v<N> - Results.xml")
   plus any PDFs; HTTP 404 when no results are posted.

Unlike ctrdata's default (one preferred country), every country is kept,
because the normaliser takes the earliest date across countries.

Payload per EudraCT number, stored as `eudract/<number>.json`:

    {"eudract_number": "...", "protocols": {"DE": "<text as downloaded>", ...},
     "results": {"file": "<latest results XML name>", "trialInformation": "<trialInformation>...</trialInformation>"}}

`results` is null on HTTP 404. Only the `<trialInformation>` element of the
latest results version is kept, verbatim: it holds the "Actual start date of
recruitment" (`recruitmentStartDate`), and the project stores what its Flags
rest on rather than bulk copies of records (docs/plan.md).

A number the register does not hold (no summary hit, e.g. a CTIS number or a
non-public adult phase 1 trial) is yielded with payload None; `store` skips it,
so no empty Registry Record is made for it.

Not exercised by the test suite. Checked against the live register on
2026-12-20 (issue #11; results by scripts/spike_fetch_eudract_results.py): downloads are UTF-8 text with CRLF line ends, the
summary lines are "EudraCT Number:          <n>" and
"Trial protocol:          DE(Completed) GB(GB - no longer in EU/EEA) ...".
"""

from __future__ import annotations

import functools
import http.cookiejar
import io
import re
import urllib.parse
import urllib.request
import zipfile
from typing import Callable, Iterable, Iterator

from .base import Fetched, http_get

BASE = "https://www.clinicaltrialsregister.eu/ctr-search"
PAGE_SIZE = 20  # fixed by the register

HttpGetBytes = Callable[[str], "bytes | None"]  # None on HTTP 404

_SUMMARY_LINE = re.compile(r"^(EudraCT Number: .+|Trial protocol: .+)$", re.MULTILINE)
_NUMBER = re.compile(r"\d{4}-\d{6}-\d{2}")
_COUNTRY = re.compile(r"\b([A-Z]{2})\(")
_TRIAL_INFO = re.compile(r"<trialInformation>.*?</trialInformation>", re.DOTALL)
_RESULTS_VERSION = re.compile(r" v(\d+) - Results\.xml$")


def cookie_http_get() -> HttpGetBytes:
    """`http_get` with a cookie jar: the register sets a session cookie on the first
    request, and ctrdata keeps a cookie file."""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    return functools.partial(http_get, opener=opener)


def results_from_zip(body: bytes | None) -> dict | None:
    """The stored results: the latest results XML's `<trialInformation>` element, verbatim.

    None when the register has no results (HTTP 404). An archive without a
    results XML or without the element gives null fields, so it stays visible.
    """
    if body is None:
        return None
    try:
        archive = zipfile.ZipFile(io.BytesIO(body))
    except zipfile.BadZipFile:
        return {"file": None, "trialInformation": None}
    xmls = [n for n in archive.namelist() if _RESULTS_VERSION.search(n)]
    if not xmls:
        return {"file": None, "trialInformation": None}
    latest = max(xmls, key=lambda n: int(_RESULTS_VERSION.search(n).group(1)))
    m = _TRIAL_INFO.search(archive.read(latest).decode("utf-8"))
    return {"file": latest, "trialInformation": m.group(0) if m else None}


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

    def __init__(self, http_get_bytes: HttpGetBytes | None = None, base: str = BASE):
        self._get_bytes = http_get_bytes or cookie_http_get()
        self._base = base

    def source_info(self) -> dict:
        return {"base": self._base}

    def _summary_page(self, query: str, page: int) -> list[tuple[str, list[str]]]:
        # A bare term becomes query=<term>; a full query string ("query=x&country=de") passes as is.
        terms = query if "=" in query else urllib.parse.urlencode({"query": query})
        url = f"{self._base}/rest/download/summary?{terms}&page={page}&mode=current_page"
        body = self._get_bytes(url)
        return parse_summary(body.decode("utf-8", errors="replace")) if body is not None else []

    def _protocol(self, number: str, cc: str) -> str:
        url = f"{self._base}/rest/download/trial/{number}/{cc}"
        body = self._get_bytes(url)
        if body is None:
            raise LookupError(f"the summary lists {cc} for {number}, but {url} answered HTTP 404")
        return body.decode("utf-8", errors="replace")

    def fetch_results(self, number: str) -> dict | None:
        """The stored results for one trial (see `results_from_zip`); None when none are posted."""
        return results_from_zip(self._get_bytes(f"{self._base}/rest/download/result/zip/xml/{number}"))

    def _payload(self, number: str, countries: list[str]) -> dict:
        protocols = {cc.upper(): self._protocol(number, cc) for cc in dict.fromkeys(countries)}
        return {"eudract_number": number, "protocols": protocols, "results": self.fetch_results(number)}

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        for number in ids:
            countries = [cc for n, ccs in self._summary_page(number, 1) if n == number for cc in ccs]
            yield number, self._payload(number, countries) if countries else None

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
