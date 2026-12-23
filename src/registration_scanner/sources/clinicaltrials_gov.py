"""ClinicalTrials.gov source (API v2). Fetches raw study JSON; nothing else.

Not exercised by the test suite (no network in tests); a periodic smoke run is
the check that it still returns parseable data.
"""

from __future__ import annotations

import urllib.parse
from typing import Callable, Iterable, Iterator

from .base import Fetched, http_get_json

API = "https://clinicaltrials.gov/api/v2"

HttpGetJson = Callable[[str], "dict | None"]  # None on HTTP 404


def nct_id(payload: dict) -> str:
    return payload["protocolSection"]["identificationModule"]["nctId"]


class ClinicalTrialsGovSource:
    name = "clinicaltrials_gov"

    def __init__(self, http_get: HttpGetJson = http_get_json, api: str = API, page_size: int = 100):
        self._get = http_get
        self._api = api
        self._page_size = page_size

    def source_info(self) -> dict:
        return {"api": self._api}

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        for record_id in ids:
            payload = self._get(f"{self._api}/studies/{urllib.parse.quote(record_id)}?format=json")
            yield (nct_id(payload), payload) if payload is not None else (record_id, None)

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """`query` is an Essie expression for `query.term`, e.g. 'AREA[SecondaryId]EUDRACT'."""
        seen = 0
        token = None
        while True:
            params = {"query.term": query, "pageSize": self._page_size, "format": "json"}
            if token:
                params["pageToken"] = token
            page = self._get(f"{self._api}/studies?{urllib.parse.urlencode(params)}") or {}
            for payload in page.get("studies", []):
                if limit is not None and seen >= limit:
                    return
                yield nct_id(payload), payload
                seen += 1
            token = page.get("nextPageToken")
            if not token:
                return
