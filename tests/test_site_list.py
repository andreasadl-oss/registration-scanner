"""The list page: what static/list.js needs to filter, sort and split records into sections."""

import json
from pathlib import Path

import pytest

from registration_scanner.cli import main

DATASET = Path(__file__).parent / "fixtures" / "site_dataset" / "flags.json"


@pytest.fixture
def list_rows(tmp_path):
    """Build the site, after `change` to the Flag dataset, and return the list's rows by record ID."""

    def _build(change=lambda dataset: None) -> dict[str, dict]:
        dataset = json.loads(DATASET.read_text())
        change(dataset)
        source = tmp_path / "flags.json"
        source.write_text(json.dumps(dataset))
        assert main(["site", "build", str(source), str(tmp_path / "out")]) == 0
        data = json.loads((tmp_path / "out" / "data" / "list.json").read_text())
        rows = [dict(zip(data["fields"], row)) for row in data["rows"]]
        for row in rows:
            row["section"] = data["sections"][row["section"]]
            if row["registration_order"] is not None:
                row["registration_order"] = data["registration_orders"][row["registration_order"]]
            row["study_type"] = data["study_types"][row["study_type"]]
        return {row["id"]: row for row in rows}

    return _build


def record(dataset, record_id):
    [match] = [r for r in dataset["records"] if r["id"] == record_id]
    return match


def test_each_record_is_in_one_section(list_rows):
    assert {id: row["section"] for id, row in list_rows().items()} == {
        "NCT09000001": "flagged",
        "NCT09000004": "order_undetermined",
        "NCT09000005": "pre_mandate",  # started 2004-06
        "NCT09000006": "flagged",  # no start date, so not known to be a Pre-mandate Study
        "2016-000001-11": "flagged",
    }


def test_a_pre_mandate_study_with_only_other_flags_is_with_the_pre_mandate_studies(list_rows):
    def change(dataset):
        record(dataset, "2016-000001-11")["pre_mandate_study"] = True

    row = list_rows(change)["2016-000001-11"]
    assert row["section"] == "pre_mandate"
    assert len(row["rules"]) == 1  # its Conflict Flag is listed there


def test_an_order_undetermined_record_with_a_flag_is_with_the_flagged_records(list_rows):
    def change(dataset):
        ref = {"registry": "clinicaltrials_gov", "id": "NCT09000004"}
        dataset["flags"].append({
            "rule": "primary_outcome_count_differs", "records": [ref], "values": {}, "description": "x",
        })

    row = list_rows(change)["NCT09000004"]
    assert row["section"] == "flagged"
    assert len(row["rules"]) == 1


def test_rows_carry_the_datasets_registration_order(list_rows):
    assert {id: row["registration_order"] for id, row in list_rows().items()} == {
        "NCT09000001": "after_start",
        "NCT09000004": "order_undetermined",
        "NCT09000005": "after_start",
        "NCT09000006": None,
        "2016-000001-11": "before_start",
    }


def test_rows_carry_the_lag_bound_and_study_type_the_filters_use(list_rows):
    def change(dataset):
        record(dataset, "NCT09000001")["study_type"] = "observational"
        record(dataset, "NCT09000006")["study_type"] = None

    rows = list_rows(change)
    # 2004-09-13 minus 2004-06-30: 31 (July) + 31 (August) + 13. The lag shown stays 3 months.
    assert (rows["NCT09000005"]["lag"], rows["NCT09000005"]["lag_min_days"]) == (3, 75)
    assert rows["NCT09000006"]["lag_min_days"] is None
    assert rows["NCT09000001"]["study_type"] == "observational"
    assert rows["NCT09000006"]["study_type"] is None
    assert rows["NCT09000005"]["study_type"] == "interventional"
