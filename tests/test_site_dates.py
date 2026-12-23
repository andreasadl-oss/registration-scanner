"""How the site shows start dates that are inferred, and dates published but unreadable."""

import json
import shutil
from pathlib import Path

import pytest

from html_page import Page
from registration_scanner.cli import main

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def build(tmp_path):
    """Snapshot fixture, with one payload edited by `edit(payload)`, -> the site."""

    def _build(name: str, payload_path: str, edit=lambda payload: None) -> Path:
        snapshot = tmp_path / "snapshot"
        shutil.copytree(FIXTURES / name, snapshot)
        path = snapshot / payload_path
        payload = json.loads(path.read_text())
        edit(payload)
        path.write_text(json.dumps(payload))
        assert main(["run", str(snapshot), str(tmp_path / "flags.json")]) == 0
        assert main(["site", "build", str(tmp_path / "flags.json"), str(tmp_path / "site")]) == 0
        return tmp_path / "site"

    return _build


def list_row(site: Path, record_id: str) -> dict:
    data = json.loads((site / "data" / "list.json").read_text())
    [row] = [row for row in data["rows"] if record_id in row]
    return dict(zip(data["fields"], row))


CTG = "clinicaltrials_gov"


def test_an_implausible_inferred_start_date_is_not_called_published(build):
    def edit(payload):
        payload["protocols"]["NL"] = payload["protocols"]["NL"].replace("3/4/2018", "2029-04-02")

    site = build("eudract_implausible_values", "eudract/2018-000666-22.json", edit)

    page = Page(site / "records/eudract/2018-000666-22.html")
    assert "2029-04-02 is after the snapshot date" in page.text
    assert "Caveat: this start date is inferred" in page.text
    assert "Inferred value 2029-04-02" in page.text
    assert "Start date taken from competent authority decision" in page.text
    assert "Published value" not in page.text


def test_an_unreadable_start_date_is_shown_as_published_with_its_text(build):
    site = build("implausible_values", f"{CTG}/NCT07100005.json")

    page = Page(site / f"records/{CTG}/NCT07100005.html")
    assert "Start date published but unreadable: “03/04/2018” (actual)" in page.text
    assert "Start date not stated" not in page.text
    assert list_row(site, "NCT07100005")["start_date"] == {
        "unreadable": "published but unreadable: “03/04/2018” (actual)"
    }


def test_unreadable_text_that_raises_no_flag_is_shown_too(build):
    # NCT02600001 has a page for another Flag, its primary outcome counts.
    def edit(payload):
        payload["protocolSection"]["statusModule"]["startDateStruct"]["date"] = "Spring <i>2018</i>"

    site = build(
        "primary_outcomes_2_registered_3_in_results", f"{CTG}/NCT02600001.json", edit
    )

    page = Page(site / f"records/{CTG}/NCT02600001.html")
    assert "Implausible Value" not in page.text
    assert "Start date published but unreadable: “Spring <i>2018</i>”" in page.text
    assert "Spring <i>" in list_row(site, "NCT02600001")["start_date"]["unreadable"]


def test_an_unreadable_authorisation_date_is_named_and_kept_beside_the_date_used(build):
    # The NL ethics committee opinion, 2018-03-20, is readable and stands in for the start.
    site = build("eudract_implausible_values", "eudract/2018-000666-22.json")

    page = Page(site / "records/eudract/2018-000666-22.html")
    assert "2018-03-20 (type not stated; inferred" in page.text
    assert (
        "also competent authority decision date published but unreadable: “3/4/2018”" in page.text
    )
    assert list_row(site, "2018-000666-22")["start_date"] == "2018-03-20"


def test_a_date_the_registry_does_not_publish_is_not_stated(build):
    def edit(payload):
        del payload["protocolSection"]["statusModule"]["startDateStruct"]

    site = build(
        "primary_outcomes_2_registered_3_in_results", f"{CTG}/NCT02600001.json", edit
    )

    assert "Start date not stated" in Page(site / f"records/{CTG}/NCT02600001.html").text
    assert list_row(site, "NCT02600001")["start_date"] is None
