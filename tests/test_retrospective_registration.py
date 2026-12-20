from conftest import flags_for, record


def test_registered_after_start_raises_retrospective_registration_with_lag(run_fixture):
    # NCT03456789: registered 2018-03-20, started (actual) 2018-01-05.
    # Hand-computed: Jan 5 -> Feb 5 = 31, -> Mar 5 = 28, -> Mar 20 = 15; 74 days.
    dataset = run_fixture("retrospective_74_days")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT03456789", "retrospective_registration")
    assert flag["registration_lag_days"] == 74
    assert flag["values"] == {
        "registration_date": "2018-03-20",
        "start_date": "2018-01-05",
        "start_date_type": "actual",
        "study_type": "interventional",
    }
