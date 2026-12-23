"""DRKS records through the pipeline (issue #20).

Fixture `drks_records` is hand-written in the exact markup of DRKS record pages: labelled `<dt>`/`<dd>`
fields, "No Entry" placeholders and ISO dates, reduced to the sections that are stored. Studies
and IDs are invented.
"""

from conftest import flags_for, links_of, record

CONFLICT = "start_date_conflict"
ACTUAL_BASIS = "actual study start date"
PLANNED_BASIS = "planned study start date"


def test_drks_record_publishes_its_actual_start_with_its_dates_type_and_ids(run_fixture):
    # DRKS09000001: planned 2019-02-01, actual 2019-03-04, registered 2019-03-20.
    # Mar 4 -> Mar 20 = 16 days. (From the planned start it would be 47.)
    dataset = run_fixture("drks_records")

    drks = record(dataset, "drks", "DRKS09000001")
    assert drks["registration_date"] == {"date": "2019-03-20", "precision": "day", "type": None}
    assert drks["start_date"] == {"date": "2019-03-04", "precision": "day", "type": "actual"}
    assert drks["start_date_basis"] == ACTUAL_BASIS
    assert drks["inferred_start_date"] is None
    assert drks["study_type"] == "interventional"
    assert drks["secondary_ids"] == [
        {"id": "NCT09000001 - ClinicalTrials.gov", "type": "Other WHO Primary Registry or Data Provider ID"},
        {"id": "2018-009999-12", "type": "EudraCT Number"},
        {"id": "EX-77 - Sponsor & Partner study number", "type": "Other secondary IDs"},
    ]
    [flag] = flags_for(dataset, "drks", "DRKS09000001", "retrospective_registration")
    assert flag["registration_lag_days"] == 16
    assert flag["values"]["start_date_basis"] == ACTUAL_BASIS


def test_linked_drks_and_ctgov_actual_starts_that_differ_raise_a_conflict_flag(run_fixture):
    # DRKS09000001 lists NCT09000001: 2019-03-04 against 2019-03-11 = 7 days.
    dataset = run_fixture("drks_records")

    [flag] = flags_for(dataset, "drks", "DRKS09000001", CONFLICT)
    assert flags_for(dataset, "clinicaltrials_gov", "NCT09000001", CONFLICT) == [flag]
    assert flag["start_date_difference_days"] == 7
    assert flag["values"]["start_dates"][1] == {
        "registry": "drks",
        "id": "DRKS09000001",
        "start_date": "2019-03-04",
        "precision": "day",
        "type": "actual",
        "basis": ACTUAL_BASIS,
        "url": "https://drks.de/search/en/trial/DRKS09000001",
    }


def test_a_drks_id_listed_by_the_other_registry_links_the_records(run_fixture):
    # Only NCT09000005 names the other record. 2020-05-04 against 2020-05-06 = 2 days.
    dataset = run_fixture("drks_records")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT09000005", CONFLICT)
    assert flag["values"]["linked_via"] == [
        {"listed_in": {"registry": "clinicaltrials_gov", "id": "NCT09000005"}, "reference": "DRKS09000005"}
    ]
    assert flag["start_date_difference_days"] == 2


def test_a_drks_id_written_with_a_separator_links_the_records(run_fixture):
    # "DRKS ID 0..." is seen live.
    dataset = run_fixture("drks_records")

    assert links_of(dataset, "NCT09000006") == {
        ("NCT09000006", "DRKS09000003", "DRKS ID 09000003"),
        ("NCT09000006", "DRKS09000004", "DRKS 09000004"),
        ("NCT09000006", "DRKS09000005", "DRKS-09000005"),
    }


def test_planned_drks_start_is_anticipated_and_raises_no_conflict_flag(run_fixture):
    # DRKS09000002 lists NCT09000002 (actual 2026-11-02) but has only a planned start,
    # 2027-03-01 ("Actual study start date" is "No Entry"). A plan after the snapshot is no error.
    dataset = run_fixture("drks_records")

    drks = record(dataset, "drks", "DRKS09000002")
    assert drks["start_date"] == {"date": "2027-03-01", "precision": "day", "type": "anticipated"}
    assert drks["start_date_basis"] == PLANNED_BASIS
    assert flags_for(dataset, "drks", "DRKS09000002") == []


def test_unreadable_actual_start_is_flagged_and_the_planned_start_is_used(run_fixture):
    # DRKS09000003: actual "31.02.2021" is no calendar date; planned 2021-02-15.
    dataset = run_fixture("drks_records")

    drks = record(dataset, "drks", "DRKS09000003")
    assert drks["study_type"] == "observational"
    assert drks["start_date"] == {"date": "2021-02-15", "precision": "day", "type": "anticipated"}
    [flag] = flags_for(dataset, "drks", "DRKS09000003", "implausible_value")
    assert flag["implausibility"] == "impossible_date"
    assert flag["values"] == {"field": "start_date", "published": "31.02.2021", "start_date_type": "actual"}


def test_no_entry_is_an_absent_value_not_an_unreadable_one(run_fixture):
    # DRKS09000004: both starts and every ID are "No Entry"; registration date "03/04/2020" is ambiguous.
    dataset = run_fixture("drks_records")

    drks = record(dataset, "drks", "DRKS09000004")
    assert drks["start_date"] is None
    assert drks["start_date_basis"] is None
    assert drks["registration_date"] is None
    assert drks["secondary_ids"] == []
    [flag] = flags_for(dataset, "drks", "DRKS09000004")
    assert flag["implausibility"] == "ambiguous_day_month"
    assert flag["values"]["field"] == "registration_date"
