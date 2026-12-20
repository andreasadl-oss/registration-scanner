"""Dates keep their precision; registration and start dates are compared at the
coarser precision of the two (fixture snapshot: date_precision)."""

import pytest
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


# Every precision combination (registration / start). ClinicalTrials.gov publishes
# registration dates at day precision only; the month- and year-precision
# registration dates below stand in for registries that publish coarser dates.
# Lags are registration minus start, in whole units of the coarser precision.
@pytest.mark.parametrize(
    "nct_id, precision, lag, order, flagged",
    [
        # day/day: 2017-06-01 vs 2017-06-01 -> same day, 0 days, not after start
        ("NCT07000011", "day", 0, "same_day", False),
        # day/month: 2018-03-20 vs 2018-03 -> both 2018-03, tie
        ("NCT07000001", "month", 0, "order_undetermined", False),
        # day/month: 2018-03-20 vs 2018-01 -> 3 - 1 = 2 months
        ("NCT07000002", "month", 2, "after_start", True),
        # month/month: 2017-11 vs 2018-02 -> Nov to Feb is 3 months, registered 3 before
        ("NCT07000003", "month", -3, "before_start", False),
        # month/month: 2019-05 vs 2019-05 -> tie
        ("NCT07000004", "month", 0, "order_undetermined", False),
        # day/year: 2016-11-30 vs 2016 -> both 2016, tie
        ("NCT07000005", "year", 0, "order_undetermined", False),
        # day/year: 2016-02-01 vs 2014 -> 2016 - 2014 = 2 years
        ("NCT07000006", "year", 2, "after_start", True),
        # month/year: 2020-01 vs 2020 -> tie
        ("NCT07000007", "year", 0, "order_undetermined", False),
        # month/year: 2020-12 vs 2021 (anticipated) -> 2020 - 2021 = -1 year
        ("NCT07000008", "year", -1, "before_start", False),
        # year/year: 2013 vs 2012 -> 1 year
        ("NCT07000009", "year", 1, "after_start", True),
        # year/year: 2015 vs 2015 -> tie
        ("NCT07000010", "year", 0, "order_undetermined", False),
    ],
)
def test_dates_are_compared_at_the_coarser_precision(run_fixture, nct_id, precision, lag, order, flagged):
    dataset = run_fixture("date_precision")

    rec = record(dataset, CTG, nct_id)
    assert rec["compared_precision"] == precision
    assert rec["registration_lag"] == lag
    assert rec["registration_lag_days"] == (lag if precision == "day" else None)
    assert rec["registration_order"] == order
    assert len(flags_for(dataset, CTG, nct_id, "retrospective_registration")) == (1 if flagged else 0)


def test_coarse_dates_keep_their_published_precision(run_fixture):
    dataset = run_fixture("date_precision")

    rec = record(dataset, CTG, "NCT07000009")
    assert rec["registration_date"] == {"date": "2013", "precision": "year", "type": "actual"}
    assert rec["start_date"] == {"date": "2012", "precision": "year", "type": "actual"}
    [flag] = flags_for(dataset, CTG, "NCT07000009", "retrospective_registration")
    assert flag["description"] == "Registration date 1 year after actual start date (compared by year)"
