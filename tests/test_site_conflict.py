"""Smoke tests: how a record page shows a start-date Conflict Flag (issue #15)."""

import json

import pytest

from html_page import Page
from registration_scanner.cli import main
from test_site import DATASET

CT = "records/clinicaltrials_gov/NCT09000001.html"
EUDRACT = "records/eudract/2016-000001-11.html"


@pytest.fixture
def build(tmp_path):
    """Build the site, optionally with the dataset's one Conflict Flag edited by `edit(flag)`."""

    def _build(edit=lambda flag: None):
        dataset = json.loads(DATASET.read_text())
        [flag] = [f for f in dataset["flags"] if f["rule"] == "start_date_conflict"]
        edit(flag)
        source = tmp_path / "flags.json"
        source.write_text(json.dumps(dataset))
        assert main(["site", "build", str(source), str(tmp_path / "out")]) == 0
        return tmp_path / "out"

    return _build


def test_both_records_pages_show_both_dates_with_precision_basis_and_source_links(build):
    site = build()

    for path in (CT, EUDRACT):
        page = Page(site / path)
        assert "2018-03-20 Actual, day precision From: start date" in page.text
        assert (
            "2018-03-01 Actual, day precision From: actual start date of recruitment (results)"
            in page.text
        )
        assert "https://clinicaltrials.gov/study/NCT09000001" in page.links
        assert (
            "https://www.clinicaltrialsregister.eu/ctr-search/search?query=2016-000001-11"
            in page.links
        )
        # Mar 1 -> Mar 20 = 19 days.
        assert "Difference: 19 days" in page.text
        assert "clinicaltrials_gov" not in page.text and "eudract " not in page.text


def test_each_page_links_to_the_other_records_page(build):
    site = build()

    assert "../../" + EUDRACT in Page(site / CT).links
    assert "../../" + CT not in Page(site / CT).links
    assert "../../" + CT in Page(site / EUDRACT).links


def test_a_link_from_one_side_names_the_record_that_lists_the_reference(build):
    page = Page(build() / EUDRACT)

    assert "ClinicalTrials.gov NCT09000001 lists “EudraCT 2016-000001-11”" in page.text
    assert "No reference back was found" in page.text


def test_a_link_from_both_sides_names_both_references(build):
    def refer_back(flag):
        flag["values"]["linked_via"].append({
            "listed_in": {"registry": "eudract", "id": "2016-000001-11"},
            "reference": "NCT09000001",
        })

    page = Page(build(refer_back) / CT)

    assert "ClinicalTrials.gov NCT09000001 lists “EudraCT 2016-000001-11”" in page.text
    assert "EU Clinical Trials Register 2016-000001-11 lists “NCT09000001”" in page.text
    assert "No reference back" not in page.text


def test_a_difference_compared_by_month_is_given_in_months(build):
    def by_month(flag):
        flag["values"]["start_dates"][0].update(start_date="2018-04", precision="month")
        flag["values"]["compared_at"] = "month"
        flag.update(start_date_difference=1, start_date_difference_days=None)

    page = Page(build(by_month) / CT)

    assert "2018-04 Actual, month precision" in page.text
    assert "Difference: 1 month , compared by month" in page.text


def test_registry_text_in_a_conflict_is_escaped_and_only_http_links_are_made(build):
    def hostile(flag):
        flag["values"]["start_dates"][1]["url"] = "javascript:alert(1)"
        flag["values"]["linked_via"][0]["reference"] = "<script>alert(1)</script>"

    page = Page(build(hostile) / CT)

    assert "<script>alert(1)</script>" in page.text
    assert not page.scripts
    assert not [link for link in page.links if "javascript" in link]
