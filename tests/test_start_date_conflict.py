from conftest import flags_for, record


def test_linked_records_with_the_same_start_date_raise_no_conflict_flag(run_fixture):
    # Only the EudraCT side refers: the IT protocol of 2019-003871-15 lists NCT04567890 (A.5.2);
    # NCT04567890 lists no secondary IDs.
    # CT.gov start (actual): 2020-03-09.
    # EudraCT results recruitment start (actual): 2020-03-09. Same day: no conflict.
    dataset = run_fixture("start_date_agree")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT04567890", "start_date_conflict") == []


def test_records_without_an_id_reference_are_never_linked(run_fixture):
    # 2019-004002-27 shares sponsor protocol code QRS-302 and title with NCT04567890 and starts
    # on a different date (DE max(2020-06-01, 2020-05-20) = 2020-06-01), but neither record
    # names the other's ID, so there is no Link and no Conflict Flag.
    dataset = run_fixture("start_date_agree")

    assert flags_for(dataset, "eudract", "2019-004002-27") == []


def test_eudract_record_carries_its_common_fields(run_fixture):
    # 2019-003871-15 (IT only): entered in EudraCT 2019-11-20; results recruitment start 2020-03-09
    # (the stand-in IT max(CA 2020-03-09, EC 2020-02-25) is the same day).
    # Lag: Nov 20 -> Dec 20 = 30, -> Jan 20 = 31, -> Feb 20 = 31, -> Mar 9 = 18; -110 days.
    dataset = run_fixture("start_date_agree")

    eudract = record(dataset, "eudract", "2019-003871-15")
    assert {k: eudract[k] for k in (
        "registry", "id", "study_type", "registration_date", "start_date",
        "registration_lag_days", "secondary_ids",
    )} == {
        "registry": "eudract",
        "id": "2019-003871-15",
        "study_type": "interventional",
        "registration_date": {"date": "2019-11-20", "precision": "day", "type": None},
        "start_date": {"date": "2020-03-09", "precision": "day", "type": "actual"},
        "registration_lag_days": -110,
        "secondary_ids": [
            {"id": "NCT04567890", "type": "a52_us_nct_clinicaltrialsgov_registry_number"},
        ],
    }


def test_start_dates_that_agree_at_the_shared_precision_raise_no_conflict_flag(run_fixture):
    # NCT04600011 lists EudraCT 2020-000155-42. CT.gov start (actual): "2020-05", month precision.
    # EudraCT results recruitment start (actual): 2020-05-26.
    # Shared precision is month: 2020-05 == 2020-05, so no conflict.
    dataset = run_fixture("start_date_agree")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT04600011", "start_date_conflict") == []
    assert record(dataset, "clinicaltrials_gov", "NCT04600011")["start_date"]["precision"] == "month"


def test_a_difference_at_month_precision_is_given_in_months_and_never_in_days(run_edited_fixture):
    # The NCT04600011 pair above with its CT.gov start changed from "2020-05" to "2020-03".
    # EudraCT results recruitment start 2020-05-26. By month: Mar -> May = 2 months.
    def start_in_march(payload):
        payload["protocolSection"]["statusModule"]["startDateStruct"]["date"] = "2020-03"

    dataset = run_edited_fixture(
        "start_date_agree", "clinicaltrials_gov/NCT04600011.json", start_in_march
    )

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT04600011", "start_date_conflict")
    assert flag["values"]["compared_at"] == "month"
    assert flag["start_date_difference"] == 2
    assert flag["start_date_difference_days"] is None
