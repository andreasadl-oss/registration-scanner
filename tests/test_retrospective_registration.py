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
        "start_date_basis": "start date",
        "study_type": "interventional",
    }


def test_registered_before_start_gives_no_flag_and_negative_lag(run_fixture):
    # NCT04123456: registered 2019-10-07, anticipated start 2019-12-01.
    # Hand-computed: Oct 7 -> Nov 7 = 31, -> Dec 1 = 24; registered 55 days before start.
    dataset = run_fixture("prospective_registration")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT04123456") == []
    assert record(dataset, "clinicaltrials_gov", "NCT04123456")["registration_lag_days"] == -55


def test_registry_record_carries_its_common_fields(run_fixture):
    dataset = run_fixture("prospective_registration")

    assert dataset["snapshot_date"] == "2026-12-20"
    assert record(dataset, "clinicaltrials_gov", "NCT04123456") == {
        "registry": "clinicaltrials_gov",
        "id": "NCT04123456",
        "url": "https://clinicaltrials.gov/study/NCT04123456",
        "study_type": "interventional",
        "registration_date": {"date": "2019-10-07", "precision": "day", "type": "actual"},
        "start_date": {"date": "2019-12-01", "precision": "day", "type": "anticipated"},
        "start_date_basis": "start date",
        "inferred_start_date": None,
        "compared_precision": "day",
        "registration_lag": -55,
        "registration_lag_days": -55,
        "registration_lag_min_days": -55,
        "registration_order": "before_start",
        "unparsed_dates": [],
        "pre_mandate_study": False,
        "secondary_ids": [
            {"id": "2019-001234-56", "type": "EUDRACT_NUMBER"},
            {"id": "U1111-1234-5678", "type": "REGISTRY"},
        ],
        # No outcomesModule in this payload; hasResults is false.
        "primary_outcome_count": None,
        "results_posted": False,
        "results_primary_outcome_count": None,
    }


def test_observational_study_with_anticipated_start_is_flagged_with_both_facts_recorded(run_fixture):
    # NCT05000001: observational, anticipated start 2021-06-15, registered 2021-08-02.
    # Hand-computed: Jun 15 -> Jul 15 = 30, -> Aug 2 = 18; 48 days.
    dataset = run_fixture("observational_anticipated_start")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT05000001", "retrospective_registration")
    assert flag["registration_lag_days"] == 48
    assert flag["values"]["start_date_type"] == "anticipated"
    assert flag["values"]["study_type"] == "observational"
    assert flag["description"] == "Registration date 48 days after anticipated start date"
    assert record(dataset, "clinicaltrials_gov", "NCT05000001")["secondary_ids"] == []


def test_observational_retrospective_registration_is_present_but_hidden_by_default(run_fixture):
    # NCT05000001 is observational: the Flag is computed but the dashboard hides it by default.
    dataset = run_fixture("observational_anticipated_start")

    assert record(dataset, "clinicaltrials_gov", "NCT05000001")["study_type"] == "observational"
    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT05000001", "retrospective_registration")
    assert flag["shown_by_default"] is False


def test_interventional_retrospective_registration_is_shown_by_default(run_fixture):
    dataset = run_fixture("retrospective_74_days")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT03456789", "retrospective_registration")
    assert flag["shown_by_default"] is True


def test_eudract_retrospective_registration_states_its_start_date_stand_in(run_fixture):
    # 2017-001234-10 (ES): entered in EudraCT 2017-07-03.
    # Authorisation stand-in: max(CA decision 2017-06-12, EC opinion 2017-05-30) = 2017-06-12.
    # Hand-computed: Jun 12 -> Jun 30 = 18, -> Jul 3 = 3; 21 days.
    # EudraCT start dates are neither anticipated nor actual, so the Flag names the stand-in.
    dataset = run_fixture("eudract_retrospective")

    [flag] = flags_for(dataset, "eudract", "2017-001234-10", "retrospective_registration")
    assert flag["registration_lag_days"] == 21
    assert flag["values"] == {
        "registration_date": "2017-07-03",
        "start_date": "2017-06-12",
        "start_date_type": None,
        "start_date_basis": (
            "competent authority decision or ethics committee opinion (later of the two), "
            "earliest country"
        ),
        "study_type": "interventional",
    }
    assert flag["description"] == (
        "Registration date 21 days after start date, taken from the competent authority "
        "decision or ethics committee opinion (later of the two), earliest country. "
        "Caveat: this start date is inferred from authorisation dates, not published as a "
        "start date, and is unreliable"
    )


def test_retrospective_registration_on_the_authorisation_stand_in_is_marked_inferred(run_fixture):
    # 2017-001234-10 has no results, so its start date is the authorisation stand-in (2017-06-12),
    # which the pipeline infers: the Flag says so in a field, not only in its description.
    dataset = run_fixture("eudract_retrospective")

    [flag] = flags_for(dataset, "eudract", "2017-001234-10", "retrospective_registration")
    assert flag["start_date_inferred"] is True


def test_retrospective_registration_on_a_published_start_is_not_marked_inferred(run_fixture):
    # NCT03456789: actual start 2018-01-05 as published by ClinicalTrials.gov.
    dataset = run_fixture("retrospective_74_days")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT03456789", "retrospective_registration")
    assert flag["start_date_inferred"] is False
    assert "Caveat" not in flag["description"]
