"""The one polite GET: which failures are retried. No network: a fake opener answers."""

import http.client
import urllib.error

import pytest

from registration_scanner.sources import base


class Response:
    def __init__(self, body):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


class Opener:
    def __init__(self, *bodies):
        self.bodies = list(bodies)

    def open(self, request, timeout):
        return Response(self.bodies.pop(0))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(base.time, "sleep", lambda seconds: None)


@pytest.mark.parametrize(
    "dropped",
    [http.client.IncompleteRead(b"half"), ConnectionResetError(), TimeoutError(), urllib.error.URLError("down")],
)
def test_a_connection_lost_while_reading_is_retried(dropped):
    assert base.http_get("https://example.org", opener=Opener(dropped, b"whole")) == b"whole"


def test_the_last_failure_is_raised():
    drops = [http.client.IncompleteRead(b"half")] * base.ATTEMPTS

    with pytest.raises(http.client.IncompleteRead):
        base.http_get("https://example.org", opener=Opener(*drops))
