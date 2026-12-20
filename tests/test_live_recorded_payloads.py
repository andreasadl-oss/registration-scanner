"""Real payloads recorded from the live registries on 2026-12-20 (issue #11), trimmed.

ClinicalTrials.gov: API v2 `/studies/<NCT>` JSON, kept modules unchanged, other modules dropped.
EudraCT: the register's per-country protocol text downloads, verbatim lines (CRLF line ends, tabs)
for the header and sections A, N and P; other section bodies dropped.
Neither EudraCT protocol carries an A.5 (other identifiers) line, as published: the Links
come from the ClinicalTrials.gov side only.
"""

from conftest import flags_for, record


def test_recorded_eudract_protocols_give_registration_and_start_proxy(run_fixture):
    # 2015-001824-43, entered per country: DE 2015-06-29, FR 2015-12-07, GB 2016-02-05,
    # CZ 2016-12-07, ES 2016-12-27, SK 2017-01-20, IT 2017-03-15 -> earliest 2015-06-29.
    # Start proxy, later of CA decision and EC opinion per country:
    #   DE max(2015-12-02, 2016-02-04) = 2016-02-04   FR max(2015-10-27, 2015-12-11) = 2015-12-11
    #   GB max(2016-03-31, 2016-10-21) = 2016-10-21   CZ max(2017-03-31, 2017-05-02) = 2017-05-02
    #   ES max(2017-03-10, 2017-03-03) = 2017-03-10   SK max(2017-03-16, 2017-02-23) = 2017-03-16
    #   IT max(2017-05-04, 2017-02-16) = 2017-05-04   -> earliest 2015-12-11.
    # Lag: Jun 29 -> Jul 29 30, Aug 29 31, Sep 29 31, Oct 29 30, Nov 29 31, Dec 11 12 = 165 -> -165.
    dataset = run_fixture("live_recorded_pairs")

    eudract = record(dataset, "eudract", "2015-001824-43")
    assert eudract["registration_date"] == {"date": "2015-06-29", "precision": "day", "type": None}
    assert eudract["start_date"] == {"date": "2015-12-11", "precision": "day", "type": None}
    assert eudract["registration_lag_days"] == -165
    assert eudract["secondary_ids"] == []
    assert flags_for(dataset, "eudract", "2015-001824-43", "retrospective_registration") == []


def test_recorded_ctgov_study_links_to_its_eudract_record_and_their_starts_differ(run_fixture):
    # NCT02586233: secondaryIdInfos [{"id": "2015-001824-43", "type": "EUDRACT_NUMBER"}].
    # CT.gov start "2015-09" (ACTUAL, month); EudraCT proxy 2015-12-11 (day).
    # Shared precision month: 2015-09 != 2015-12 -> one Conflict Flag, no day difference.
    dataset = run_fixture("live_recorded_pairs")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT02586233", "start_date_conflict")
    assert flag["records"] == [
        {"registry": "clinicaltrials_gov", "id": "NCT02586233"},
        {"registry": "eudract", "id": "2015-001824-43"},
    ]
    assert flag["values"]["compared_at"] == "month"
    assert flag["values"]["linked_via"] == ["2015-001824-43"]
    assert [(s["start_date"], s["type"]) for s in flag["values"]["start_dates"]] == [
        ("2015-09", "actual"),
        ("2015-12-11", None),
    ]
    assert "start_date_difference_days" not in flag


def test_recorded_ctgov_study_registered_the_month_after_its_actual_start(run_fixture):
    # NCT02586233: first submitted 2015-10-21, start 2015-09 ACTUAL.
    # Compared by month: 2015-10 - 2015-09 = 1 month -> Retrospective Registration.
    # Results posted; 1 primary outcome registered and 1 PRIMARY measure in results -> no indicator.
    dataset = run_fixture("live_recorded_pairs")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT02586233", "retrospective_registration")
    assert flag["registration_lag"] == 1
    assert flag["compared_precision"] == "month"
    assert flag["values"]["start_date_type"] == "actual"
    assert flags_for(dataset, "clinicaltrials_gov", "NCT02586233", "primary_outcome_count_differs") == []
    study = record(dataset, "clinicaltrials_gov", "NCT02586233")
    assert (study["primary_outcome_count"], study["results_posted"], study["results_primary_outcome_count"]) == (1, True, 1)


def test_recorded_old_ctgov_start_date_without_a_type(run_fixture):
    # NCT01045447 (submitted 2010-01-08) publishes startDateStruct {"date": "2010-01"} with no
    # "type" at all, as older records do. Registration and start share month 2010-01:
    # Order Undetermined, no Retrospective Registration.
    dataset = run_fixture("live_recorded_pairs")

    study = record(dataset, "clinicaltrials_gov", "NCT01045447")
    assert study["start_date"] == {"date": "2010-01", "precision": "month", "type": None}
    assert study["registration_order"] == "order_undetermined"
    assert flags_for(dataset, "clinicaltrials_gov", "NCT01045447", "retrospective_registration") == []


def test_recorded_untyped_start_still_conflicts_with_the_eudract_proxy(run_fixture):
    # 2008-005767-34 proxy: SE max(2009-09-23, 2009-10-07) = 2009-10-07,
    # FR max(2009-09-24, 2009-11-04) = 2009-11-04, PL max(2009-12-08, 2009-11-02) = 2009-12-08
    # -> 2009-10-07. CT.gov NCT01045447 start 2010-01 (no type). By month 2010-01 != 2009-10.
    dataset = run_fixture("live_recorded_pairs")

    [flag] = flags_for(dataset, "eudract", "2008-005767-34", "start_date_conflict")
    assert [(s["id"], s["start_date"], s["type"]) for s in flag["values"]["start_dates"]] == [
        ("NCT01045447", "2010-01", None),
        ("2008-005767-34", "2009-10-07", None),
    ]


def test_recorded_placeholder_identifier_is_not_a_secondary_id(run_fixture):
    # 2009-014409-15 (PT only) publishes "A.5.1 ISRCTN (...) number: ---": no identifier, so the
    # record lists no secondary IDs. It is still Linked from NCT01280929's secondary ID.
    dataset = run_fixture("live_recorded_pairs")

    assert record(dataset, "eudract", "2009-014409-15")["secondary_ids"] == []
    assert len(flags_for(dataset, "eudract", "2009-014409-15", "start_date_conflict")) == 1
