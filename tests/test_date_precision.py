"""Dates keep their precision; registration and start dates are compared at the
coarser precision of the two (fixture snapshot: date_precision)."""

from conftest import flags_for, record

CTG = "clinicaltrials_gov"


def test_same_month_at_month_precision_is_order_undetermined_without_flag(run_fixture):
    # NCT07000001: start "2018-03" (actual), registered 2018-03-20.
    # Compared at month precision: 2018-03 vs 2018-03, a tie, so it is unknowable which came first.
    dataset = run_fixture("date_precision")

    rec = record(dataset, CTG, "NCT07000001")
    assert rec["start_date"] == {"date": "2018-03", "precision": "month", "type": "actual"}
    assert rec["compared_precision"] == "month"
    assert rec["registration_order"] == "order_undetermined"
    assert flags_for(dataset, CTG, "NCT07000001", "retrospective_registration") == []


def test_registered_in_a_later_month_raises_retrospective_registration_in_months(run_fixture):
    # NCT07000002: start "2018-01" (actual), registered 2018-03-20.
    # Compared at month precision: 2018-03 minus 2018-01 = 2 months. No lag in days is defined.
    dataset = run_fixture("date_precision")

    [flag] = flags_for(dataset, CTG, "NCT07000002", "retrospective_registration")
    assert flag["compared_precision"] == "month"
    assert flag["registration_lag"] == 2
    assert flag["registration_lag_days"] is None
    assert flag["values"]["start_date"] == "2018-01"
    assert flag["description"] == (
        "Registration date 2 months after actual start date (compared by month)"
    )
