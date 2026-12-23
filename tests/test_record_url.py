from conftest import record


def test_every_record_carries_its_public_source_page(run_fixture):
    # None of these records needs a Flag for its source page to be published.
    dataset = run_fixture("start_date_agree")

    assert record(dataset, "clinicaltrials_gov", "NCT04567890")["url"] == (
        "https://clinicaltrials.gov/study/NCT04567890"
    )
    assert record(dataset, "eudract", "2019-003871-15")["url"] == (
        "https://www.clinicaltrialsregister.eu/ctr-search/search?query=2019-003871-15"
    )
