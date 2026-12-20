from conftest import flags_for, record

CTG = "clinicaltrials_gov"
RULE = "implausible_value"


def test_actual_start_date_after_snapshot_date_is_flagged(run_fixture):
    # NCT07100001: actual start 2027-03-15; snapshot date 2026-12-20.
    # 2027-03-15 - 2026-12-20 = 11 (rest of Dec) + 31 + 28 + 15 = 85 days in the future.
    dataset = run_fixture("implausible_values")

    [flag] = flags_for(dataset, CTG, "NCT07100001", RULE)
    assert flag["implausibility"] == "future_start_date"
    assert flag["values"] == {
        "field": "start_date",
        "published": "2027-03-15",
        "start_date_type": "actual",
        "snapshot_date": "2026-12-20",
    }
    assert flag["description"] == "Actual start date 2027-03-15 is after the snapshot date 2026-12-20"


def test_anticipated_start_date_in_the_future_is_not_flagged(run_fixture):
    # NCT07100002: anticipated start 2027-06. Planning to start later is normal.
    dataset = run_fixture("implausible_values")

    assert flags_for(dataset, CTG, "NCT07100002", RULE) == []


def test_actual_start_in_the_snapshot_month_is_not_future(run_fixture):
    # NCT07100003: actual start "2026-12" (month precision); snapshot 2026-12-20.
    # At month precision the start ties with the snapshot month, so it may
    # already have happened: not future.
    dataset = run_fixture("implausible_values")

    assert flags_for(dataset, CTG, "NCT07100003", RULE) == []
