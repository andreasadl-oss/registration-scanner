"""registration_lag_min_days: the smallest lag in days that the published dates allow.

It is the earliest day the registration date can mean minus the latest day the
start date can mean, each over that date's own range (fixture snapshot: date_precision).
"""

import pytest
from conftest import record

CTG = "clinicaltrials_gov"


@pytest.mark.parametrize(
    "nct_id, days",
    [
        # 2017-06-01 vs 2017-06-01: the same day
        ("NCT07000011", 0),
        # 2018-03-20 minus the last day of 2018-03: 20 - 31
        ("NCT07000001", -11),
        # 2018-03-20 minus the last day of 2018-01: 28 days of February + 20
        ("NCT07000002", 48),
        # first day of 2017-11 minus 2018-02-28: 30 (Nov) + 31 (Dec) + 31 (Jan) + 27, before start
        ("NCT07000003", -119),
        # first minus last day of 2019-05
        ("NCT07000004", -30),
        # 2016-11-30 minus 2016-12-31
        ("NCT07000005", -31),
        # 2016-02-01 minus 2014-12-31: 365 (2015) + 31 (January) + 1
        ("NCT07000006", 397),
        # 2020-01-01 minus 2020-12-31, a leap year of 366 days
        ("NCT07000007", -365),
        # 2020-12-01 minus 2021-12-31: a year of 365 days + 30
        ("NCT07000008", -395),
        # 2013-01-01 minus 2012-12-31: one year apart can be one day apart
        ("NCT07000009", 1),
        # 2015-01-01 minus 2015-12-31
        ("NCT07000010", -364),
    ],
)
def test_smallest_lag_the_published_dates_allow(run_fixture, nct_id, days):
    assert record(run_fixture("date_precision"), CTG, nct_id)["registration_lag_min_days"] == days


def test_it_is_the_registration_lag_when_both_dates_are_days(run_fixture):
    # NCT04123456: 55 days before start (worked out in test_retrospective_registration.py).
    rec = record(run_fixture("prospective_registration"), CTG, "NCT04123456")
    assert rec["registration_lag_min_days"] == rec["registration_lag_days"] == -55


def test_it_is_null_without_both_dates(run_fixture):
    rec = record(run_fixture("implausible_values"), CTG, "NCT07100005")
    assert rec["start_date"] is None
    assert rec["registration_lag_min_days"] is None
