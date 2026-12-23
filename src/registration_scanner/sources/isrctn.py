"""ISRCTN registry source. Fetches records from the public XML API; nothing else.

    https://www.isrctn.com/api/query/format/default?q=<query>&limit=<n>

The reply is `<allTrials totalCount="N">` with one `<fullTrial>` per record.
There is no paging: `limit` is the only control, and `limit=0` gives the count
alone. An unknown ID gives `totalCount="0"`, not HTTP 404. A query the API does
not understand is searched as plain text, so check the count.

Payload per record, stored as `isrctn/<ISRCTN>.json`:

    {"isrctn_id": "ISRCTN12345678", "xml": "<fullTrial>...</fullTrial>"}

`personal_data.strip` reduces `xml` to the elements the pipeline reads before it
is stored.

Not exercised by the test suite. Checked against the live registry on 2026-12-23
(issue #19).
"""

from __future__ import annotations

import re
import urllib.parse
from typing import Callable, Iterable, Iterator

from .base import Fetched, http_get

API = "https://www.isrctn.com/api/query/format/default"

HttpGet = Callable[[str], "bytes | None"]

_TOTAL = re.compile(r'<allTrials\b[^>]*\btotalCount="(\d+)"')
_RECORD = re.compile(r"<fullTrial>.*?</fullTrial>", re.DOTALL)
_ID = re.compile(r'<trial\b[^>]*\bpublicIdentifierCanonical="(ISRCTN\d{8})"')
#: Records read when looking up one ID: a search for it can also find records that mention it.
_LOOKUP_LIMIT = 100


class ISRCTNSource:
    name = "isrctn"

    def __init__(self, get: HttpGet = http_get, base: str = API):
        self._get = get
        self._base = base

    def source_info(self) -> dict:
        return {"source": "ISRCTN registry, XML API", "api": self._base}

    def _query(self, query: str, limit: int) -> tuple[int, list[tuple[str, dict]]]:
        """How many records match, and the first `limit` of them."""
        body = self._get(f"{self._base}?{urllib.parse.urlencode({'q': query, 'limit': limit})}")
        page = (body or b"").decode("utf-8")
        total = _TOTAL.search(page)
        if total is None:
            raise LookupError(f"unexpected reply from the ISRCTN API for {query!r}")
        records = []
        for xml in _RECORD.findall(page):
            found = _ID.search(xml)
            if found is None:
                raise LookupError(f"a record without an ISRCTN in the reply for {query!r}")
            records.append((found.group(1), {"isrctn_id": found.group(1), "xml": xml}))
        return int(total.group(1)), records

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        for isrctn_id in ids:
            _, records = self._query(isrctn_id, _LOOKUP_LIMIT)
            yield isrctn_id, dict(records).get(isrctn_id)

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """`query` is the API's search text, e.g. 'leukaemia' or 'primaryStudyDesign:Other'."""
        if limit is None:
            limit, _ = self._query(query, 0)
        if limit:
            yield from self._query(query, limit)[1]
