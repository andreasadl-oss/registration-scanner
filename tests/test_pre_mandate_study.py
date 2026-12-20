from conftest import flags_for, record

CTG = "clinicaltrials_gov"


def test_study_started_before_2005_is_marked_pre_mandate(run_fixture):
    # NCT00100001: start "2003-09" (actual), registered 2006-01-12.
    # 2003 is before the 2005 ICMJE mandate. Compared by month:
    # (2006 - 2003) * 12 + (1 - 9) = 36 - 8 = 28 months.
    dataset = run_fixture("pre_mandate_study")

    assert record(dataset, CTG, "NCT00100001")["pre_mandate_study"] is True
    [flag] = flags_for(dataset, CTG, "NCT00100001", "retrospective_registration")
    assert flag["registration_lag"] == 28
    assert flag["pre_mandate_study"] is True


def test_year_precision_start_in_2003_registered_2006_is_pre_mandate(run_fixture):
    # NCT00100002: start "2003" (actual, year precision), registered 2006-05-10.
    # 2003 is before the 2005 ICMJE mandate. Compared by year: 2006 - 2003 = 3 years;
    # no day-precision lag.
    dataset = run_fixture("pre_mandate_study")

    rec = record(dataset, CTG, "NCT00100002")
    assert rec["pre_mandate_study"] is True
    assert rec["start_date"] == {"date": "2003", "precision": "year", "type": "actual"}
    assert rec["compared_precision"] == "year"
    [flag] = flags_for(dataset, CTG, "NCT00100002", "retrospective_registration")
    assert flag["compared_precision"] == "year"
    assert flag["registration_lag"] == 3
    assert flag["registration_lag_days"] is None
    assert flag["pre_mandate_study"] is True
    assert flag["description"] == "Registration date 3 years after actual start date (compared by year)"


def test_study_started_after_2005_is_not_pre_mandate(run_fixture):
    # NCT03456789: actual start 2018-01-05.
    dataset = run_fixture("retrospective_74_days")

    [flag] = flags_for(dataset, CTG, "NCT03456789", "retrospective_registration")
    assert flag["pre_mandate_study"] is False
