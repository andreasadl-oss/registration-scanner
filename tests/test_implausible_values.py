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
        "start_date_basis": "start date",
        "snapshot_date": "2026-12-20",
    }
    assert flag["start_date_inferred"] is False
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


def test_start_before_1990_is_flagged_alongside_the_records_other_flags(run_fixture):
    # NCT07100004: actual start "1987-06", registered 2001-03-14.
    # 1987 < 1990, so Implausible Value. The record is still retrospectively
    # registered, compared by month: (2001 - 1987) * 12 + (3 - 6) = 168 - 3 = 165 months.
    dataset = run_fixture("implausible_values")

    [flag] = flags_for(dataset, CTG, "NCT07100004", RULE)
    assert flag["implausibility"] == "start_date_before_1990"
    assert flag["values"] == {
        "field": "start_date",
        "published": "1987-06",
        "start_date_type": "actual",
        "start_date_basis": "start date",
    }
    assert flag["description"] == "Actual start date 1987-06 is before 1990"

    assert record(dataset, CTG, "NCT07100004")["start_date"] == {
        "date": "1987-06",
        "precision": "month",
        "type": "actual",
    }
    [retrospective] = flags_for(dataset, CTG, "NCT07100004", "retrospective_registration")
    assert retrospective["registration_lag"] == 165


# ClinicalTrials.gov publishes ISO dates, so NCT07100005 and NCT07100006 are
# synthetic payloads: the CT.gov shape with a start date as another registry
# might publish it.


def test_ambiguous_day_month_start_date_is_flagged_and_record_kept(run_fixture):
    # NCT07100005: start "03/04/2018" could be 3 April or 4 March 2018.
    dataset = run_fixture("implausible_values")

    [flag] = flags_for(dataset, CTG, "NCT07100005", RULE)
    assert flag["implausibility"] == "ambiguous_day_month"
    assert flag["values"] == {
        "field": "start_date",
        "published": "03/04/2018",
        "start_date_type": "actual",
    }
    assert flag["description"] == "Actual start date 03/04/2018 has an ambiguous day/month order"

    # The record stays in the dataset; its start date is not guessed.
    rec = record(dataset, CTG, "NCT07100005")
    assert rec["start_date"] is None
    assert rec["registration_date"] == {"date": "2018-05-02", "precision": "day", "type": "actual"}
    assert flags_for(dataset, CTG, "NCT07100005", "retrospective_registration") == []


def test_start_date_with_out_of_range_parts_is_flagged_as_impossible(run_fixture):
    # NCT07100006: start "2018-02-30". February 2018 has 28 days.
    dataset = run_fixture("implausible_values")

    [flag] = flags_for(dataset, CTG, "NCT07100006", RULE)
    assert flag["implausibility"] == "impossible_date"
    assert flag["values"] == {
        "field": "start_date",
        "published": "2018-02-30",
        "start_date_type": "actual",
    }
    assert flag["description"] == "Actual start date 2018-02-30 is not a calendar date"
    assert record(dataset, CTG, "NCT07100006")["start_date"] is None


# EudraCT protocols publish dates as text; one the normaliser cannot read is
# kept verbatim and judged the same way as on ClinicalTrials.gov.

EUDRACT = "eudract"


def test_eudract_impossible_competent_authority_decision_date_is_flagged(run_fixture):
    # 2018-000555-11 (DE): "N. Date of Competent Authority Decision: 31/02/2018".
    # Read day-first or month-first, neither 31 February nor the 2nd of month 31 exists.
    dataset = run_fixture("eudract_implausible_values")

    [flag] = flags_for(dataset, EUDRACT, "2018-000555-11", RULE)
    assert flag["implausibility"] == "impossible_date"
    assert flag["values"] == {
        "field": "competent_authority_decision_date",
        "published": "31/02/2018",
        "competent_authority_decision_date_type": None,
    }
    assert flag["description"] == (
        "Competent authority decision date 31/02/2018 is not a calendar date"
    )


def test_eudract_ambiguous_competent_authority_decision_date_is_flagged(run_fixture):
    # 2018-000666-22 (NL): "N. Date of Competent Authority Decision: 3/4/2018",
    # which is 3 April or 4 March 2018.
    dataset = run_fixture("eudract_implausible_values")

    [flag] = flags_for(dataset, EUDRACT, "2018-000666-22", RULE)
    assert flag["implausibility"] == "ambiguous_day_month"
    assert flag["values"] == {
        "field": "competent_authority_decision_date",
        "published": "3/4/2018",
        "competent_authority_decision_date_type": None,
    }
    assert flag["description"] == (
        "Competent authority decision date 3/4/2018 has an ambiguous day/month order"
    )


def test_future_authorisation_stand_in_is_flagged_as_an_inferred_start_date(run_edited_fixture):
    # 2018-000666-22 (NL) has no results, so the later of its two authorisation dates stands in
    # for a start date: competent authority decision 2029-04-02, after the 2026-12-20 snapshot.
    def edit(payload):
        payload["protocols"]["NL"] = payload["protocols"]["NL"].replace("3/4/2018", "2029-04-02")

    dataset = run_edited_fixture("eudract_implausible_values", "eudract/2018-000666-22.json", edit)

    [flag] = flags_for(dataset, EUDRACT, "2018-000666-22", RULE)
    assert flag["implausibility"] == "future_start_date"
    assert flag["start_date_inferred"] is True
    assert flag["values"] == {
        "field": "start_date",
        "inferred": "2029-04-02",  # not "published": the register publishes no start date
        "start_date_type": None,
        "start_date_basis": (
            "competent authority decision or ethics committee opinion (later of the two), "
            "earliest country"
        ),
        "snapshot_date": "2026-12-20",
    }
    assert flag["description"] == (
        "Start date 2029-04-02 is after the snapshot date 2026-12-20. Caveat: this start date is "
        "inferred from authorisation dates, not published as a start date, and is unreliable"
    )


def test_authorisation_stand_in_before_1990_carries_the_same_caveat(run_edited_fixture):
    def edit(payload):
        text = payload["protocols"]["NL"].replace("3/4/2018", "1918-04-02")
        payload["protocols"]["NL"] = text.replace("2018-03-20", "1918-03-20")

    dataset = run_edited_fixture("eudract_implausible_values", "eudract/2018-000666-22.json", edit)

    [flag] = flags_for(dataset, EUDRACT, "2018-000666-22", RULE)
    assert flag["implausibility"] == "start_date_before_1990"
    assert flag["start_date_inferred"] is True
    assert "published" not in flag["values"]
    assert flag["description"].startswith("Start date 1918-04-02 is before 1990. Caveat: ")


def test_unreadable_dates_are_kept_on_the_record_with_or_without_a_flag(run_edited_fixture):
    # "Spring 2018" is not shaped like a date, so it raises no Flag; it was published all the same.
    def edit(payload):
        payload["protocolSection"]["statusModule"]["startDateStruct"]["date"] = "Spring 2018"

    dataset = run_edited_fixture("implausible_values", f"{CTG}/NCT07100006.json", edit)

    assert flags_for(dataset, CTG, "NCT07100006", RULE) == []
    unread = record(dataset, CTG, "NCT07100006")
    assert unread["start_date"] is None
    assert unread["unparsed_dates"] == [
        {"field": "start_date", "published": "Spring 2018", "type": "actual"}
    ]
    assert record(dataset, CTG, "NCT07100005")["unparsed_dates"] == [
        {"field": "start_date", "published": "03/04/2018", "type": "actual"}
    ]
    assert record(dataset, CTG, "NCT07100001")["unparsed_dates"] == []
