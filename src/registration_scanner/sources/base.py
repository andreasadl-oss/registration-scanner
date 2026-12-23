"""The common registry-source interface.

A registry source fetches raw payloads from one registry and stores them in a
dated snapshot. It holds no parsing or Flag logic: turning payloads into
Registry Records is the normaliser's job, and Flags are the Flag engine's.
"""

from __future__ import annotations

import datetime as dt
import http.client
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Iterable, Iterator, Protocol

from ..personal_data import strip
from ..snapshot import write_payloads

#: Sent with every registry request: a generic, descriptive client name.
USER_AGENT = "registration-scanner/0.1 (registry metadata research tool)"
#: Seconds to wait before a request to a registry, to stay polite; doubled on each retry.
REQUEST_DELAY = 1.0
#: Tries per request. Only transient failures are retried (see `http_get`).
ATTEMPTS = 3
#: HTTP statuses worth retrying: rate limiting and server-side errors.
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})

#: (record id, raw payload), or (record id, None) when the registry holds no such record.
Fetched = tuple[str, "dict | None"]
#: `http_get` or a stand-in for it: (url, headers=..., data=None for GET, bytes for POST).
HttpRequest = Callable[..., "bytes | None"]


def http_get(
    url: str,
    headers: dict[str, str] | None = None,
    opener: urllib.request.OpenerDirector | None = None,
    timeout: float = 120,
    data: bytes | None = None,
) -> bytes | None:
    """The one polite request every registry request goes through.

    Sends the generic User-Agent, waits REQUEST_DELAY before the request and
    twice as long before each retry, and retries up to ATTEMPTS times on
    network errors (also while reading the body), timeouts and RETRY_STATUSES. Returns None on HTTP 404 (the
    registry holds no such thing); any other HTTP error is raised at once.
    `opener` keeps state such as cookies between requests (EudraCT needs it).
    `data` makes it a form POST (the DRKS search needs it).
    """
    open_ = (opener or urllib.request.build_opener()).open
    req = urllib.request.Request(url, data=data, headers={**(headers or {}), "User-Agent": USER_AGENT})
    for retry in range(ATTEMPTS - 1):
        try:
            return _get_once(open_, req, timeout, REQUEST_DELAY * 2**retry)
        except (OSError, http.client.HTTPException) as e:  # URLError and timeouts are OSErrors
            if isinstance(e, urllib.error.HTTPError) and e.code not in RETRY_STATUSES:
                raise
    return _get_once(open_, req, timeout, REQUEST_DELAY * 2 ** (ATTEMPTS - 1))


def _get_once(open_, req: urllib.request.Request, timeout: float, delay: float) -> bytes | None:
    time.sleep(delay)
    try:
        with open_(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def http_get_json(url: str) -> dict | None:
    """`http_get` for a JSON API: the parsed body, or None on HTTP 404."""
    body = http_get(url, headers={"Accept": "application/json"})
    return json.loads(body) if body is not None else None


class RegistrySource(Protocol):
    #: Directory name in the snapshot and `registry` value of its Registry Records.
    name: str

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        """Yield (record id, raw payload) for each requested record, with None as the
        payload when the registry holds no such record."""
        ...

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        """Yield (record id, raw payload) for each record matching a registry search."""
        ...

    def source_info(self) -> dict:
        """Provenance stored in the snapshot manifest (API base URL, etc.)."""
        ...


class SearchThenFetchSource:
    """`fetch_by_ids` and `fetch_by_query` for a registry whose search lists IDs and whose records
    are requested one by one: a subclass gives `_payload` and `_search`."""

    def _payload(self, record_id: str) -> dict | None:
        """The record's raw payload, or None when the registry holds no such record."""
        raise NotImplementedError

    def _search(self, query: str, limit: int | None) -> list[str]:
        """IDs of the records matching the registry's own search text, e.g. 'leukemia'."""
        raise NotImplementedError

    def fetch_by_ids(self, ids: Iterable[str]) -> Iterator[Fetched]:
        for record_id in ids:
            yield record_id, self._payload(record_id)

    def fetch_by_query(self, query: str, limit: int | None = None) -> Iterator[tuple[str, dict]]:
        # The whole search first: a search may keep its pages in a session that record requests also use.
        for record_id in self._search(query, limit):
            payload = self._payload(record_id)
            if payload is not None:
                yield record_id, payload


def store(
    source: RegistrySource,
    payloads: Iterable[Fetched],
    snapshot_dir: Path | str,
    snapshot_date: dt.date | None = None,
) -> int:
    """Write fetched payloads from `source` into a dated snapshot.

    An ID the registry does not hold (payload None) is not stored, so no empty
    Registry Record is made for it. Personal and contact data are removed
    before storing (`personal_data.strip`). Returns the number of payloads stored.
    """
    return write_payloads(
        snapshot_dir,
        source.name,
        ((record_id, strip(source.name, payload)) for record_id, payload in payloads if payload is not None),
        snapshot_date or dt.date.today(),
        source.source_info(),
    )
