import json
import shutil
import socket
from pathlib import Path

import pytest

from registration_scanner.pipeline import run

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests run on fixtures on disk only; any network connection is an error."""

    def refuse(*args, **kwargs):
        raise RuntimeError("network access attempted in a test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def run_fixture(tmp_path):
    """Run the pipeline on a snapshot fixture and return the Flag dataset as written to disk."""

    def _run(name: str) -> dict:
        out = tmp_path / "flags.json"
        run(FIXTURES / name, out)
        return json.loads(out.read_text())

    return _run


@pytest.fixture
def run_edited_fixture(tmp_path):
    """Run the pipeline on a copy of a snapshot fixture with one payload edited by `edit(payload)`."""

    def _run(name: str, payload_path: str, edit) -> dict:
        snapshot = tmp_path / "snapshot"
        shutil.copytree(FIXTURES / name, snapshot)
        path = snapshot / payload_path
        payload = json.loads(path.read_text())
        edit(payload)
        path.write_text(json.dumps(payload))
        out = tmp_path / "flags.json"
        run(snapshot, out)
        return json.loads(out.read_text())

    return _run


def record(dataset: dict, registry: str, record_id: str) -> dict:
    [match] = [r for r in dataset["records"] if r["registry"] == registry and r["id"] == record_id]
    return match


def flags_for(dataset: dict, registry: str, record_id: str, rule: str | None = None) -> list[dict]:
    ref = {"registry": registry, "id": record_id}
    return [
        f
        for f in dataset["flags"]
        if ref in f["records"] and (rule is None or f["rule"] == rule)
    ]


def links_of(dataset: dict, record_id: str) -> set[tuple[str, str, str]]:
    """(source ID, target ID, reference) of every Link to or from the record, each listed once."""
    links = [
        (l["source"]["id"], l["target"]["id"], l["via"])
        for l in dataset["links"]
        if record_id in (l["source"]["id"], l["target"]["id"])
    ]
    assert len(links) == len(set(links))
    return set(links)
