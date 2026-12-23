"""ISRCTN records through the pipeline (issue #19).

Fixture `isrctn_records` is hand-written in the exact XML of the ISRCTN API: UTC date-times, empty
elements for absent values, reduced to the elements that are stored. Studies and IDs are invented.
"""

from conftest import flags_for, links_of, record

BASIS = "recruitment start date (planned or actual not stated)"


def test_isrctn_record_publishes_its_dates_study_type_and_ids(run_fixture):
    # ISRCTN09000001: recruitment start 2019-03-04T00:00:00.000Z, assigned 2019-03-20T10:20:30.129454Z.
    # ISRCTN never says whether the start is planned or actual, so it has no type.
    dataset = run_fixture("isrctn_records")

    isrctn = record(dataset, "isrctn", "ISRCTN09000001")
    assert isrctn["registration_date"] == {"date": "2019-03-20", "precision": "day", "type": None}
    assert isrctn["start_date"] == {"date": "2019-03-04", "precision": "day", "type": None}
    assert isrctn["start_date_basis"] == BASIS
    assert isrctn["inferred_start_date"] is None
    assert isrctn["study_type"] == "interventional"
    assert isrctn["secondary_ids"] == [
        {"id": "NCT09100001", "type": "nct"},
        {"id": "2018-009998-15", "type": "ctis"},
        {"id": "Sponsor & Partner EX-77", "type": "Protocol serial number"},
    ]


def test_retrospective_registration_says_the_kind_of_start_is_not_stated(run_fixture):
    # Mar 4 -> Mar 20 = 16 days.
    dataset = run_fixture("isrctn_records")

    [flag] = flags_for(dataset, "isrctn", "ISRCTN09000001", "retrospective_registration")
    assert flag["registration_lag_days"] == 16
    assert flag["shown_by_default"] is True
    assert flag["values"]["start_date_type"] is None
    assert flag["values"]["start_date_basis"] == BASIS
    assert flag["description"] == (
        "Registration date 16 days after start date, taken from the "
        "recruitment start date (planned or actual not stated)"
    )


def test_observational_and_other_studies_keep_their_study_type(run_fixture):
    dataset = run_fixture("isrctn_records")

    assert record(dataset, "isrctn", "ISRCTN09000002")["study_type"] == "observational"
    assert record(dataset, "isrctn", "ISRCTN09000003")["study_type"] == "other"


def test_unreadable_start_date_is_flagged_not_dropped(run_fixture):
    # ISRCTN09000002: "2021-02-31T00:00:00.000Z" is no calendar date.
    dataset = run_fixture("isrctn_records")

    assert record(dataset, "isrctn", "ISRCTN09000002")["start_date"] is None
    [flag] = flags_for(dataset, "isrctn", "ISRCTN09000002")
    assert flag["implausibility"] == "impossible_date"
    assert flag["values"] == {"field": "start_date", "published": "2021-02-31", "start_date_type": None}


def test_an_empty_start_date_is_absent_not_unreadable(run_fixture):
    # ISRCTN09000003: `<recruitmentStart/>` and no secondary numbers.
    dataset = run_fixture("isrctn_records")

    isrctn = record(dataset, "isrctn", "ISRCTN09000003")
    assert isrctn["registration_date"]["date"] == "2020-06-01"
    assert isrctn["start_date"] is None
    assert isrctn["start_date_basis"] is None
    assert isrctn["secondary_ids"] == []
    assert flags_for(dataset, "isrctn", "ISRCTN09000003") == []


def test_ids_an_isrctn_record_lists_link_it_to_the_other_registries(run_fixture):
    dataset = run_fixture("isrctn_records")

    assert links_of(dataset, "ISRCTN09000001") == {
        ("ISRCTN09000001", "NCT09100001", "NCT09100001"),
        ("ISRCTN09000001", "2018-009998-15", "2018-009998-15"),
    }


def test_an_isrctn_number_listed_by_another_registry_links_the_records(run_fixture):
    # NCT09100004 lists "ISRCTN 09000004"; two EudraCT protocols give an A.5.1 ISRCTN number, one
    # without the prefix. The bare "09000005" that NCT09100004 lists is not labelled as an ISRCTN.
    dataset = run_fixture("isrctn_records")

    assert links_of(dataset, "ISRCTN09000004") == {
        ("2018-009997-16", "ISRCTN09000004", "09000004"),
        ("NCT09100004", "ISRCTN09000004", "ISRCTN 09000004"),
    }
    assert links_of(dataset, "ISRCTN09000005") == {("2018-009996-17", "ISRCTN09000005", "ISRCTN09000005")}


def test_an_untyped_isrctn_start_raises_no_conflict_flag(run_fixture):
    # Every Linked record has an actual start that differs from the ISRCTN one (ADR 0002).
    dataset = run_fixture("isrctn_records")

    linked = {link["target"]["id"] for link in dataset["links"]} | {link["source"]["id"] for link in dataset["links"]}
    assert {"ISRCTN09000001", "ISRCTN09000004", "ISRCTN09000005"} <= linked
    assert record(dataset, "clinicaltrials_gov", "NCT09100001")["start_date"]["date"] == "2019-03-11"
    assert [f for f in dataset["flags"] if f["rule"] == "start_date_conflict"] == []


def test_a_future_start_of_unstated_kind_is_a_plan_not_an_implausible_value(run_fixture):
    # ISRCTN09000006: assigned 2026-12-10, recruitment start 2027-03-01, snapshot 2026-12-20.
    # ISRCTN defines the date as anticipated or actual; one that has not come yet can only be a plan.
    dataset = run_fixture("isrctn_records")

    assert record(dataset, "isrctn", "ISRCTN09000006")["start_date"] == {
        "date": "2027-03-01", "precision": "day", "type": None,
    }
    assert flags_for(dataset, "isrctn", "ISRCTN09000006") == []
