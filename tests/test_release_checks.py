"""The checks the scheduled workflows run: scripts/smoke_check.py and scripts/check_release.py."""

import json
from pathlib import Path

import check_release
import smoke_check
from registration_scanner.sources import SOURCES

FIXTURES = Path(__file__).parent / "fixtures"


def test_every_registry_source_has_a_smoke_check():
    assert set(smoke_check.KNOWN) == set(SOURCES)


def test_smoke_check_accepts_a_record_with_both_dates_and_reports_lost_ones():
    path = FIXTURES / "eudract_recruitment_start" / "eudract" / "2018-002740-82.json"
    payload = json.loads(path.read_text())
    assert smoke_check.problems("eudract", payload) == []

    # Without results the start date falls back to the authorisation date, which must not pass.
    [problem] = smoke_check.problems("eudract", {**payload, "results": None})
    assert "expected 'actual start date of recruitment" in problem

    study = json.loads((FIXTURES / "eudract_recruitment_start/clinicaltrials_gov/NCT02404363.json").read_text())
    assert smoke_check.problems("clinicaltrials_gov", study) == []
    del study["protocolSection"]["statusModule"]["startDateStruct"]
    assert smoke_check.problems("clinicaltrials_gov", study) == ["no start date"]
    assert smoke_check.problems("clinicaltrials_gov", None)


def test_smoke_check_fails_when_a_source_raises(monkeypatch):
    monkeypatch.setattr(smoke_check, "SOURCES", {"isrctn": BrokenSource})

    assert smoke_check.main(["isrctn"]) == 1


class BrokenSource:
    def fetch_by_ids(self, ids):
        raise ValueError("not XML")


def _data(total: int, dated: int) -> dict:
    return {
        "records": [
            {"registry": "clinicaltrials_gov", "registration_date": {}, "start_date": None}
            | ({"registration_date": {"date": "2020"}, "start_date": {"date": "2020"}} if n < dated else {})
            for n in range(total)
        ]
    }


def test_release_check_refuses_incomplete_undated_and_oversized_builds():
    def problems(total, dated, size=1):
        return check_release.problems(_data(total, dated), size, min_records=100)

    assert problems(100, 100) == []
    assert len(problems(99, 99)) == 1
    assert len(problems(100, 50)) == 1
    assert len(problems(100, 100, 960_000_000)) == 1
    assert problems(0, 0)


def test_site_size_counts_what_packing_adds_to_small_files(tmp_path):
    (tmp_path / "records").mkdir()
    (tmp_path / "records" / "a.html").write_bytes(b"x")
    (tmp_path / "b.html").write_bytes(b"x" * 513)

    assert check_release.packed_size(tmp_path) == (512 + 512) + (512 + 1024)
