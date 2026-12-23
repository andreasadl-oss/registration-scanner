from conftest import flags_for, record

RULE = "primary_outcome_count_differs"


def test_more_primary_outcomes_in_results_than_registered_raises_flag_with_both_counts(run_fixture):
    # NCT02600001: outcomesModule lists 2 primary outcomes (HbA1c, fasting plasma glucose).
    # resultsSection lists 5 outcome measures: 3 PRIMARY, 1 SECONDARY, 1 POST_HOC -> 3 primary.
    # Registered 2015-10-14, before the 2015-11-02 start, so this is the only Flag.
    dataset = run_fixture("primary_outcomes_2_registered_3_in_results")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT02600001")
    assert flag["rule"] == RULE
    assert flag["values"] == {
        "primary_outcome_count": 2,
        "results_primary_outcome_count": 3,
    }
    assert flag["description"] == (
        "2 primary outcomes registered, 3 primary outcomes in posted results"
    )

    rec = record(dataset, "clinicaltrials_gov", "NCT02600001")
    assert rec["primary_outcome_count"] == 2
    assert rec["results_posted"] is True
    assert rec["results_primary_outcome_count"] == 3


def test_one_primary_outcome_is_described_in_the_singular(run_edited_fixture):
    # NCT02600001 as above, with fasting plasma glucose dropped: 1 registered, 3 in results.
    dataset = run_edited_fixture(
        "primary_outcomes_2_registered_3_in_results",
        "clinicaltrials_gov/NCT02600001.json",
        lambda p: p["protocolSection"]["outcomesModule"]["primaryOutcomes"].pop(),
    )

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT02600001")
    assert flag["description"] == (
        "1 primary outcome registered, 3 primary outcomes in posted results"
    )


def test_record_without_posted_results_gets_no_primary_outcome_flag(run_fixture):
    # NCT03100002: 2 registered primary outcomes, hasResults false, no resultsSection.
    # Registered 2017-03-27, before the 2017-05-08 start, so no Flag of any kind.
    dataset = run_fixture("primary_outcomes_no_results")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT03100002") == []

    rec = record(dataset, "clinicaltrials_gov", "NCT03100002")
    assert rec["primary_outcome_count"] == 2
    assert rec["results_posted"] is False
    assert rec["results_primary_outcome_count"] is None
