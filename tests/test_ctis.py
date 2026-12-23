"""CTIS records through the pipeline (issue #21).

Fixture `ctis_records` is hand-written in the exact JSON of the CTIS public API: ISO dates, absent
keys for unpublished values, reduced to the fields that are stored. Studies and IDs are invented.
"""

import pytest
from conftest import flags_for, links_of, record

CONFLICT = "start_date_conflict"
EU_ONLY_BASIS = "overall start date of the trial in the EU/EEA"
NOT_EU_ONLY_BASIS = "overall start date of the trial in the EU/EEA (trial not limited to the EU/EEA, or not stated)"
RESET_BASIS = (
    "overall start date of the trial in the EU/EEA (on or after the CTIS decision, although the estimated start "
    "is earlier; possibly reset in the transition from EudraCT)"
)
ESTIMATED_BASIS = "estimated recruitment start date in the EU/EEA"


def test_ctis_record_publishes_its_dates_study_type_and_ids(run_fixture):
    # 2024-599901-11-00: first submitted 2024-05-02 (a modification followed on 2025-02-03),
    # started in the EU 2024-09-10, estimated 2024-09-01. May 2 -> Sep 10 = 131 days.
    dataset = run_fixture("ctis_records")

    ctis = record(dataset, "ctis", "2024-599901-11-00")
    assert ctis["registration_date"] == {"date": "2024-05-02", "precision": "day", "type": None}
    assert ctis["start_date"] == {"date": "2024-09-10", "precision": "day", "type": "actual"}
    assert ctis["start_date_basis"] == EU_ONLY_BASIS
    assert ctis["inferred_start_date"] is None
    assert ctis["study_type"] == "interventional"
    assert ctis["registration_lag_days"] == -131
    assert ctis["secondary_ids"] == [
        {"id": "165600", "type": "IND"},
        {"id": "NCT09200001", "type": "nctNumber"},
        {"id": "U1111-0000-0001", "type": "whoUniversalTrialNumber"},
    ]
    assert flags_for(dataset, "ctis", "2024-599901-11-00", "retrospective_registration") == []


def test_a_transitioned_trial_links_to_its_eudract_record(run_fixture):
    # 2024-599903-13-01 publishes the EudraCT number it was transitioned from, and repeats it as a
    # secondary ID (seen live): still one Link.
    dataset = run_fixture("ctis_records")

    assert links_of(dataset, "2018-009995-18") == {
        ("2024-599903-13-01", "2018-009995-18", "2018-009995-18"),
        ("NCT09200003", "2018-009995-18", "2018-009995-18"),
    }


def test_a_ctis_number_links_with_or_without_its_version_suffix(run_fixture):
    # Without it (ISRCTN's usual form, and with en dashes on ClinicalTrials.gov), and with an
    # earlier version's: "-00" names the same trial as the resubmitted "-01".
    dataset = run_fixture("ctis_records")

    assert links_of(dataset, "2024-599901-11-00") == {
        ("2024-599901-11-00", "NCT09200001", "NCT09200001"),
        ("ISRCTN09200001", "2024-599901-11-00", "2024-599901-11"),
    }
    assert links_of(dataset, "2024-599902-12-00") == {
        ("2024-599902-12-00", "NCT09200002", "NCT09200002"),
        ("NCT09200002", "2024-599902-12-00", "2024\u2013599902\u201312"),
    }
    assert ("NCT09200003", "2024-599903-13-01", "EU CT 2024-599903-13-00") in links_of(dataset, "2024-599903-13-01")


def test_eu_only_start_that_differs_raises_a_conflict_flag(run_fixture):
    # CTIS says "EEA only": 2024-09-10 against ClinicalTrials.gov's 2024-09-03 = 7 days.
    dataset = run_fixture("ctis_records")

    [flag] = flags_for(dataset, "ctis", "2024-599901-11-00", CONFLICT)
    assert flag["start_date_difference_days"] == 7
    assert flag["values"]["start_dates"][1] == {
        "registry": "ctis",
        "id": "2024-599901-11-00",
        "start_date": "2024-09-10",
        "precision": "day",
        "type": "actual",
        "basis": EU_ONLY_BASIS,
        "url": "https://euclinicaltrials.eu/ctis-public/view/2024-599901-11-00",
    }


@pytest.mark.parametrize(
    "ctis_id, why",
    [("2024-599902-12-00", "also has sites in Mexico"), ("2024-599905-15-00", "publishes no trial region")],
)
def test_a_start_not_known_to_be_eu_only_raises_no_conflict_flag(run_fixture, ctis_id, why):
    # Linked to a record with the actual start 2024-06-01, which may be outside the EU.
    dataset = run_fixture("ctis_records")

    assert links_of(dataset, ctis_id)
    ctis = record(dataset, "ctis", ctis_id)
    assert ctis["start_date"] == {"date": "2024-09-10", "precision": "day", "type": "actual"}
    assert ctis["start_date_basis"] == NOT_EU_ONLY_BASIS
    assert flags_for(dataset, "ctis", ctis_id) == []


def test_a_transitioned_trial_has_no_registration_date_on_its_ctis_record(run_fixture):
    # 2024-599903-13-01 was submitted to CTIS on 2024-11-20, the day of its transition; it started
    # 2019-04-03. Its EudraCT record keeps the date of its first registration.
    dataset = run_fixture("ctis_records")

    ctis = record(dataset, "ctis", "2024-599903-13-01")
    assert ctis["registration_date"] is None
    assert ctis["registration_lag_days"] is None
    assert flags_for(dataset, "ctis", "2024-599903-13-01", "retrospective_registration") == []
    assert record(dataset, "eudract", "2018-009995-18")["registration_date"]["date"] == "2018-12-10"


def test_a_transitioned_trial_with_its_original_start_still_raises_a_conflict_flag(run_fixture):
    # Started 2019-04-03, before its CTIS decision (2025-01-13); its EudraCT recruitment start is
    # 2019-04-01, 2 days earlier.
    dataset = run_fixture("ctis_records")

    assert record(dataset, "ctis", "2024-599903-13-01")["start_date_basis"] == EU_ONLY_BASIS
    [conflict] = flags_for(dataset, "ctis", "2024-599903-13-01", CONFLICT)
    assert conflict["start_date_difference_days"] == 2


def test_a_start_that_looks_reset_in_the_transition_raises_no_conflict_flag(run_fixture):
    # 2024-599907-17-00: EU start 2025-01-13, the day of its CTIS decision, but estimated 2019-03-01.
    # Linked to NCT09200007, which started 2019-04-03.
    dataset = run_fixture("ctis_records")

    assert links_of(dataset, "2024-599907-17-00") == {("2024-599907-17-00", "NCT09200007", "NCT09200007")}
    ctis = record(dataset, "ctis", "2024-599907-17-00")
    assert ctis["start_date"] == {"date": "2025-01-13", "precision": "day", "type": "actual"}
    assert ctis["start_date_basis"] == RESET_BASIS
    assert flags_for(dataset, "ctis", "2024-599907-17-00") == []


def test_estimated_start_is_anticipated_and_raises_no_conflict_flag(run_fixture):
    # 2024-599904-14-00 has no EU start, only an estimate, 2027-02-01. It lists NCT09200004
    # (actual 2026-10-01). A plan after the snapshot is no error.
    dataset = run_fixture("ctis_records")

    ctis = record(dataset, "ctis", "2024-599904-14-00")
    assert ctis["start_date"] == {"date": "2027-02-01", "precision": "day", "type": "anticipated"}
    assert ctis["start_date_basis"] == ESTIMATED_BASIS
    assert links_of(dataset, "2024-599904-14-00")
    assert flags_for(dataset, "ctis", "2024-599904-14-00") == []


def test_unreadable_dates_are_flagged_not_dropped(run_fixture):
    # 2024-599906-16-00: EU start "2024-02-31" and estimate "31/02/2024" are no calendar dates.
    dataset = run_fixture("ctis_records")

    assert record(dataset, "ctis", "2024-599906-16-00")["start_date"] is None
    flags = flags_for(dataset, "ctis", "2024-599906-16-00", "implausible_value")
    assert [(f["implausibility"], f["values"]["published"], f["values"]["start_date_type"]) for f in flags] == [
        ("impossible_date", "2024-02-31", "actual"),
        ("impossible_date", "31/02/2024", "anticipated"),
    ]
