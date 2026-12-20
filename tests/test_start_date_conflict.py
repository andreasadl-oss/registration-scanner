from conftest import flags_for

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
