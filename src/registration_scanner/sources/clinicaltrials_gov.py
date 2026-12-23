"""ClinicalTrials.gov source (API v2). Fetches raw study JSON; nothing else.

Not exercised by the test suite (no network in tests); a periodic smoke run is
the check that it still returns parseable data.
"""

from __future__ import annotations

import urllib.parse
from typing import Callable, Iterable, Iterator

from .base import Fetched, http_get_json

API = "https://clinicaltrials.gov/api/v2"

#: What the normaliser reads, for fetching the whole registry instead of 17 KB per study.
#: Secondary and other outcomes are asked for only so that `outcomesModule` is present when a study
#: has no primary outcome: an absent module means "not reported", not zero.
FIELDS = (
    "protocolSection.identificationModule.nctId",
    "protocolSection.identificationModule.secondaryIdInfos",
    "protocolSection.statusModule.studyFirstSubmitDate",
    "protocolSection.statusModule.startDateStruct",
    "protocolSection.designModule.studyType",
    "protocolSection.outcomesModule.primaryOutcomes.measure",
    "protocolSection.outcomesModule.secondaryOutcomes.measure",
    "protocolSection.outcomesModule.otherOutcomes.measure",
    "resultsSection.outcomeMeasuresModule.outcomeMeasures.type",
    "hasResults",
)
MAX_PAGE_SIZE = 1000  # the API's limit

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
        return self._search({"query.term": query, "pageSize": self._page_size}, limit)

    def fetch_all(self, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """Every study in the registry, reduced to FIELDS."""
        return self._search({"fields": ",".join(FIELDS), "pageSize": MAX_PAGE_SIZE}, limit)

    def _search(self, search: dict, limit: int | None) -> Iterator[tuple[str, dict]]:
        seen = 0
        token = None
        while True:
            params = {**search, "format": "json"}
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
