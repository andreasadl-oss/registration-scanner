from conftest import flags_for, record

CTGOV_URL = "https://clinicaltrials.gov/study/NCT03812345"
EUCTR_URL = "https://www.clinicaltrialsregister.eu/ctr-search/search?query=2018-000412-31"


def test_linked_records_with_different_start_dates_raise_one_conflict_flag(run_fixture):
    # NCT03812345 lists "EudraCT 2018-000412-31" as a secondary ID, and the DE protocol of
    # 2018-000412-31 lists NCT03812345 back: one Linked pair.
    # CT.gov start (actual): 2019-02-11.
    # EudraCT start: per country the later of CA decision and EC opinion,
    #   DE max(2018-05-14, 2018-05-02) = 2018-05-14, FR max(2018-06-20, 2018-06-01) = 2018-06-20;
    #   earliest country -> 2018-05-14.
    # Difference: May 14 -> Feb 14 = 31+30+31+31+30+31+30+31+31 = 276, minus 3 to Feb 11 = 273 days.
    dataset = run_fixture("start_date_conflict")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT03812345", "start_date_conflict")
    assert flags_for(dataset, "eudract", "2018-000412-31", "start_date_conflict") == [flag]
    assert flag["records"] == [
        {"registry": "clinicaltrials_gov", "id": "NCT03812345"},
        {"registry": "eudract", "id": "2018-000412-31"},
    ]
    assert flag["values"] == {
        "start_dates": [
            {
                "registry": "clinicaltrials_gov",
                "id": "NCT03812345",
                "start_date": "2019-02-11",
                "precision": "day",
                "type": "actual",
                "basis": "start date",
                "url": CTGOV_URL,
            },
            {
                "registry": "eudract",
                "id": "2018-000412-31",
                "start_date": "2018-05-14",
                "precision": "day",
                "type": None,
                "basis": "competent authority decision or ethics committee opinion (later of the two), earliest country",
                "url": EUCTR_URL,
            },
        ],
        "compared_at": "day",
        "linked_via": ["EudraCT 2018-000412-31", "NCT03812345"],
    }
    assert flag["start_date_difference_days"] == 273
    assert flag["description"] == (
        "Linked Registry Records give different start dates: "
        "2019-02-11 (clinicaltrials_gov NCT03812345) and 2018-05-14 (eudract 2018-000412-31)"
    )


def test_linked_records_with_the_same_start_date_raise_no_conflict_flag(run_fixture):
    # Only the EudraCT side refers: the IT protocol of 2019-003871-15 lists NCT04567890 (A.5.2);
    # NCT04567890 lists no secondary IDs.
    # CT.gov start (actual): 2020-03-09.
    # EudraCT start: IT max(CA 2020-03-09, EC 2020-02-25) = 2020-03-09. Same day: no conflict.
    dataset = run_fixture("start_date_agree")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT04567890", "start_date_conflict") == []


def test_records_without_an_id_reference_are_never_linked(run_fixture):
    # 2019-004002-27 shares sponsor protocol code QRS-302 and title with NCT04567890 and starts
    # on a different date (DE max(2020-06-01, 2020-05-20) = 2020-06-01), but neither record
    # names the other's ID, so there is no Link and no Conflict Flag.
    dataset = run_fixture("start_date_agree")

    assert flags_for(dataset, "eudract", "2019-004002-27") == []


def test_eudract_record_carries_its_common_fields(run_fixture):
    # 2019-003871-15 (IT only): entered in EudraCT 2019-11-20; start proxy 2020-03-09.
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
        "start_date": {"date": "2020-03-09", "precision": "day", "type": None},
        "registration_lag_days": -110,
        "secondary_ids": [
            {"id": "NCT04567890", "type": "a52_us_nct_clinicaltrialsgov_registry_number"},
        ],
    }


def test_start_dates_that_agree_at_the_shared_precision_raise_no_conflict_flag(run_fixture):
    # NCT04600011 lists EudraCT 2020-000155-42. CT.gov start (actual): "2020-05", month precision.
    # EudraCT start: DE max(CA 2020-05-22, EC 2020-04-30) = 2020-05-22.
    # Shared precision is month: 2020-05 == 2020-05, so no conflict.
    dataset = run_fixture("start_date_agree")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT04600011", "start_date_conflict") == []
    assert record(dataset, "clinicaltrials_gov", "NCT04600011")["start_date"]["precision"] == "month"
