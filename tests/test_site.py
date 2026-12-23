"""Smoke tests: the static site builds from a small Flag dataset."""

import json
from html.parser import HTMLParser
from pathlib import Path

import pytest

from registration_scanner.cli import main

DATASET = Path(__file__).parent / "fixtures" / "site_dataset" / "flags.json"


class Page(HTMLParser):
    """The visible text, links and scripts of a page, as a browser would see them."""

    def __init__(self, path: Path):
        super().__init__()
        self.links: list[str] = []
        self.scripts: list[str | None] = []
        self._text: list[str] = []
        self.feed(path.read_text())
        self.text = " ".join(" ".join(self._text).split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "script":
            self.scripts.append(attrs.get("src"))

    def handle_data(self, data):
        self._text.append(data)


@pytest.fixture
def site(tmp_path):
    out = tmp_path / "site"
    assert main(["site", "build", str(DATASET), str(out)]) == 0
    return out


CT = "records/clinicaltrials_gov"


def test_record_page_states_each_flag_with_its_rule_and_values(site):
    page = Page(site / CT / "NCT09000001.html")

    # Retrospective Registration: 2018-03-20 -> 2018-04-26 is 37 days.
    assert "Registration date 37 days after actual start date" in page.text
    assert "2018-04-26" in page.text and "2018-03-20" in page.text
    # Primary-outcome-count indicator.
    assert "2 primary outcomes registered, 3 primary outcomes in posted results" in page.text
    # Conflict Flag with the Linked EudraCT record's start date.
    assert "Linked Registry Records give different actual start dates" in page.text
    assert "2018-03-01" in page.text
    for rule in ("Retrospective Registration", "Primary-outcome-count indicator", "Start-date Conflict Flag"):
        assert rule in page.text
    assert "https://clinicaltrials.gov/study/NCT09000001" in page.links


def test_month_precision_lag_is_never_shown_as_days(site):
    page = Page(site / CT / "NCT09000005.html")

    assert "3 months" in page.text
    assert "3 days" not in page.text
    assert "Pre-mandate Study" in page.text


def test_inferred_start_date_is_marked_as_inferred(tmp_path):
    # 2017-001234-10 has no published start date: the pipeline stands in an authorisation date.
    snapshot = Path(__file__).parent / "fixtures" / "eudract_retrospective"
    main(["run", str(snapshot), str(tmp_path / "flags.json")])
    main(["site", "build", str(tmp_path / "flags.json"), str(tmp_path / "out")])

    page = Page(tmp_path / "out" / "records" / "eudract" / "2017-001234-10.html")
    assert "inferred, not published as a start date" in page.text
    data = json.loads((tmp_path / "out" / "data" / "list.json").read_text())
    assert data["rows"][0][data["fields"].index("start_date_inferred")] == 1


def test_order_undetermined_record_has_a_page_that_says_it_is_not_a_flag(site):
    page = Page(site / CT / "NCT09000004.html")

    assert "Order Undetermined" in page.text
    assert "same month" in page.text
    assert "No Flag was raised" in page.text


def test_records_with_nothing_to_show_get_no_page(site):
    assert not (site / CT / "NCT09000003.html").exists()


def test_registry_text_is_escaped_and_only_http_links_are_made(site):
    page = Page(site / CT / "NCT09000006.html")

    assert "<script>alert(1)</script>" in page.text  # as text, not as a tag
    assert None not in page.scripts
    assert not [link for link in page.links if "javascript" in link]


def test_every_page_shows_the_dates_attribution_notice_and_nav(site):
    pages = sorted(site.rglob("*.html"))
    assert len(pages) == 9  # four top-level pages, and five records with a Flag or Order Undetermined

    for path in pages:
        page = Page(path)
        assert "A Flag is a reason to check, not proof" in page.text
        assert "Snapshot of 2026-12-20" in page.text
        assert "fetched 2026-12-19" in page.text  # ClinicalTrials.gov, the day before
        assert "U.S. National Library of Medicine" in page.text
        assert "© European Medicines Agency" in page.text
        for href in page.links:
            if not href.startswith(("http://", "https://")):
                target = (path.parent / (href.split("#")[0] or path.name)).resolve()
                assert target.is_file(), f"{href} on {path.name}"


def test_list_data_holds_every_record_with_a_page(site):
    data = json.loads((site / "data" / "list.json").read_text())
    rows = [dict(zip(data["fields"], row)) for row in data["rows"]]

    assert [row["id"] for row in rows] == [
        "NCT09000001", "NCT09000004", "NCT09000005", "NCT09000006", "2016-000001-11",
    ]
    assert [data["rules"][i]["name"] for i in rows[0]["rules"]] == [
        "Retrospective Registration", "Start-date Conflict Flag", "Primary-outcome-count indicator",
    ]
    assert (rows[0]["lag"], data["precisions"][rows[0]["lag_precision"]]) == (37, "day")
    assert (rows[2]["lag"], data["precisions"][rows[2]["lag_precision"]]) == (3, "month")


def test_lookup_index_tells_records_with_a_page_from_records_without_a_flag(site):
    found = {"page": [], "no_flag": []}
    for shard in (site / "lookup").glob("*.json"):
        for registry in json.loads(shard.read_text()).values():
            for state, ids in registry.items():
                found[state] += ids

    assert sorted(found["page"]) == [
        "2016-000001-11", "NCT09000001", "NCT09000004", "NCT09000005", "NCT09000006",
    ]
    assert found["no_flag"] == ["NCT09000003"]


def test_download_holds_flags_and_the_records_they_rest_on(site):
    assert "data/flags.json" in Page(site / "index.html").links
    published = json.loads((site / "data" / "flags.json").read_text())
    dataset = json.loads(DATASET.read_text())

    assert published["flags"] == dataset["flags"]
    assert [r["id"] for r in published["records"]] == [
        "NCT09000001", "NCT09000004", "NCT09000005", "NCT09000006", "2016-000001-11",
    ]
    assert published["records"][0]["url"] == "https://clinicaltrials.gov/study/NCT09000001"
    # The file travels without the site, so it carries the attribution and the notice.
    assert "European Medicines Agency" in json.dumps(published["attribution"], ensure_ascii=False)
    assert "not proof" in published["notice"]


def test_no_page_or_data_ranks_records(site):
    # ADR 0001: nothing is labelled priority, suspicion, risk or score.
    for path in site.rglob("*.*"):
        text = path.read_text().lower()
        for word in ("priority", "suspicio", "risk", "score"):
            assert word not in text, f"{word} in {path.name}"


def test_record_ids_cannot_escape_the_records_directory(tmp_path):
    dataset = json.loads(DATASET.read_text())
    ref = {"registry": "clinicaltrials_gov", "id": "../../CTRI/2018/01"}
    dataset["records"] = [{**dataset["records"][0], **ref}]
    dataset["flags"] = [{**dataset["flags"][0], "records": [ref]}]
    source = tmp_path / "flags.json"
    source.write_text(json.dumps(dataset))
    main(["site", "build", str(source), str(tmp_path / "out")])

    pages = {p.relative_to(tmp_path / "out").as_posix() for p in tmp_path.rglob("*.html")}
    assert {page for page in pages if "/" in page} == {
        "records/clinicaltrials_gov/~2e~~2e~~2f~~2e~~2e~~2f~CTRI~2f~2018~2f~01.html",
    }


def test_site_builds_from_a_pipeline_dataset(tmp_path):
    snapshot = Path(__file__).parent / "fixtures" / "live_recorded_pairs"
    main(["run", str(snapshot), str(tmp_path / "flags.json")])

    assert main(["site", "build", str(tmp_path / "flags.json"), str(tmp_path / "out")]) == 0


def test_build_refuses_a_directory_with_files_in_it(site):
    with pytest.raises(FileExistsError):
        main(["site", "build", str(DATASET), str(site)])
