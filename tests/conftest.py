import json
from pathlib import Path

import pytest

from registration_scanner.pipeline import run

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def run_fixture(tmp_path):
    """Run the pipeline on a snapshot fixture and return the Flag dataset as written to disk."""

    def _run(name: str) -> dict:
        out = tmp_path / "flags.json"
        run(FIXTURES / name, out)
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
