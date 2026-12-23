"""EU Clinical Trials Information System (CTIS) source. Fetches raw payloads; nothing else.

The public portal's own JSON API. It is undocumented, so it can change without notice.

1. Record: `GET retrieve/{CTIS number}`. The number needs its version suffix
   ("2024-512345-12-00"; without it the API answers HTTP 400). A number it does
   not hold gives an empty object with HTTP 200, not HTTP 404.
2. Search: `POST search` with JSON criteria. It gives summaries (dates as
   dd/mm/yyyy), so each record found is then retrieved. It lists at most the
   first 10,000 trials: later pages are empty and report
   a total of 0.

Payload per trial, stored as `ctis/<CTIS number>.json`: the record's JSON,
which `personal_data.strip` reduces to the fields the pipeline reads.

Not exercised by the test suite. Checked against the live API on 2026-12-23
(issue #21).
"""

from __future__ import annotations

import json
import urllib.parse
from typing import Callable, Iterable, Iterator

from .base import Fetched, http_get

API = "https://euclinicaltrials.eu/ctis-public-api"
PAGE_SIZE = 100

HttpRequest = Callable[..., "bytes | None"]  # (url, headers=..., data=None for GET, bytes for POST)


class CTISSource:
    name = "ctis"

    def __init__(self, http_request: HttpRequest = http_get, base: str = API):
        self._request = http_request
        self._base = base

    def source_info(self) -> dict:
        return {"source": "CTIS public portal API (undocumented)", "api": self._base}

    def _json(self, path: str, body: dict | None = None) -> dict:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        data = json.dumps(body).encode() if body is not None else None
        reply = self._request(f"{self._base}/{path}", headers=headers, data=data)
        if reply is None:
            raise LookupError(f"CTIS API has no {path} (HTTP 404); it may have changed")
        return json.loads(reply)

    def _payload(self, ct_number: str) -> dict | None:
        payload = self._json(f"retrieve/{urllib.parse.quote(ct_number)}")
        if not payload:
            return None
        if payload.get("ctNumber") != ct_number:
            raise LookupError(f"asked CTIS for {ct_number} but got {payload.get('ctNumber')}")
        return payload

    def _search(self, query: str, limit: int | None) -> list[str]:
        """Numbers of the matching trials, most recently decided first."""
        numbers: dict[str, None] = {}
        page = 1
        while limit is None or len(numbers) < limit:
            reply = self._json(
                "search",
                {
                    "pagination": {"page": page, "size": PAGE_SIZE},
                    "searchCriteria": {"containAll": query},
                    "sort": {"property": "decisionDate", "direction": "DESC"},
                },
            )
            numbers.update(dict.fromkeys(row["ctNumber"] for row in reply["data"]))
            if not reply["pagination"]["nextPage"]:
                total = reply["pagination"]["totalRecords"]
                if len(numbers) != total:
                    raise LookupError(
                        f"CTIS listed {len(numbers)} trials but reports {total}; it lists at most 10,000, so narrow the query"
                    )
                break
            page += 1
        return list(numbers)[:limit]

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        """`ids` are full CTIS numbers, version suffix included."""
        for ct_number in ids:
            yield ct_number, self._payload(ct_number)

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """`query` is the portal's "contain all of these terms" search, e.g. 'leukemia'."""
        for ct_number in self._search(query, limit):
            payload = self._payload(ct_number)
            if payload is not None:
                yield ct_number, payload
