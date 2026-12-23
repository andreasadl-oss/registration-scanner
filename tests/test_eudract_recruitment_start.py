"""Start-date Conflict Flags compare only published actual start dates (ADR 0002, issue #24).

Fixture `eudract_recruitment_start` holds real payloads from the spike snapshot
(`data/snapshots/spike-2026-12-20.tar.gz`), trimmed like `live_recorded_pairs`:
ClinicalTrials.gov API v2 JSON with the status, identification, design and outcomes modules;
EudraCT protocol texts verbatim for the header and sections A, N and P; and the EudraCT
results download reduced to the `<trialInformation>` element of the latest results XML
(its `<sponsors>` block dropped), or null where the register answered 404 (no results).
"""

from conftest import flags_for, record

RULE = "start_date_conflict"
STAND_IN_BASIS = (
    "competent authority decision or ethics committee opinion (later of the two), earliest country"
)
RECRUITMENT_BASIS = "actual start date of recruitment (results)"


def test_ctgov_actual_start_and_eudract_recruitment_start_that_differ_raise_a_conflict_flag(run_fixture):
    # NCT03859973 lists 2018-002740-82 (EUDRACT_NUMBER); start 2019-04-15 ACTUAL.
    # 2018-002740-82 results: <recruitmentStartDate>2019-06-06T00:00:00+02:00 -> 2019-06-06.
    # Difference: Apr 15 -> May 15 = 30, -> Jun 6 = 22; 52 days.
    dataset = run_fixture("eudract_recruitment_start")

    [flag] = flags_for(dataset, "clinicaltrials_gov", "NCT03859973", RULE)
    assert flags_for(dataset, "eudract", "2018-002740-82", RULE) == [flag]
    assert flag["values"] == {
        "start_dates": [
            {
                "registry": "clinicaltrials_gov",
                "id": "NCT03859973",
                "start_date": "2019-04-15",
                "precision": "day",
                "type": "actual",
                "basis": "start date",
                "url": "https://clinicaltrials.gov/study/NCT03859973",
            },
            {
                "registry": "eudract",
                "id": "2018-002740-82",
                "start_date": "2019-06-06",
                "precision": "day",
                "type": "actual",
                "basis": RECRUITMENT_BASIS,
                "url": "https://www.clinicaltrialsregister.eu/ctr-search/search?query=2018-002740-82",
            },
        ],
        "compared_at": "day",
        "linked_via": [
            {
                "listed_in": {"registry": "clinicaltrials_gov", "id": "NCT03859973"},
                "reference": "2018-002740-82",
            },
        ],
    }
    assert flag["start_date_difference"] == 52  # in units of compared_at
    assert flag["start_date_difference_days"] == 52
    assert flag["description"] == (
        "Linked Registry Records give different actual start dates: "
        "2019-04-15 (ClinicalTrials.gov NCT03859973) and "
        "2019-06-06 (EU Clinical Trials Register 2018-002740-82)"
    )


def test_eudract_authorisation_stand_in_raises_no_conflict_flag_and_stays_in_the_dataset(run_fixture):
    # NCT02404363 lists 2014-001463-12; start 2016-01-11 ACTUAL.
    # 2014-001463-12 has no results (HTTP 404, stored as null), so no recruitment start.
    # Stand-in: FR max(CA 2015-02-23, EC 2015-03-13) = 2015-03-13. Not an actual start: no Flag,
    # although 2016-01-11 and 2015-03-13 differ.
    dataset = run_fixture("eudract_recruitment_start")

    assert flags_for(dataset, "clinicaltrials_gov", "NCT02404363", RULE) == []
    eudract = record(dataset, "eudract", "2014-001463-12")
    assert eudract["start_date"] == {"date": "2015-03-13", "precision": "day", "type": None}
    assert eudract["start_date_basis"] == STAND_IN_BASIS
    assert eudract["inferred_start_date"] == {
        "date": "2015-03-13", "precision": "day", "type": None, "basis": STAND_IN_BASIS,
    }


def test_a_pair_linked_from_both_sides_gets_one_conflict_flag(run_fixture):
    # NCT03953456 lists 2019-000645-12, and its NL protocol lists NCT03953456 (A.5.2).
    # CT.gov start 2019-08-16 ACTUAL; recruitment start 2019-08-20; Aug 16 -> Aug 20 = 4 days.
    dataset = run_fixture("eudract_recruitment_start")

    [flag] = flags_for(dataset, "eudract", "2019-000645-12", RULE)
    assert flag["values"]["linked_via"] == [
        {
            "listed_in": {"registry": "clinicaltrials_gov", "id": "NCT03953456"},
            "reference": "2019-000645-12",
        },
        {
            "listed_in": {"registry": "eudract", "id": "2019-000645-12"},
            "reference": "NCT03953456",
        },
    ]
    assert flag["start_date_difference_days"] == 4


def test_anticipated_ctgov_start_raises_no_conflict_flag(run_fixture):
    # Fixture `eudract_recruitment_start_anticipated` is the NCT03953456 pair above with one edit:
    # startDateStruct.type changed from ACTUAL to ESTIMATED (no real Linked pair in the spike has an
    # anticipated CT.gov start and a EudraCT recruitment start). 2019-08-16 anticipated against
    # 2019-08-20 actual differ by 4 days, but an anticipated start is not compared.
    dataset = run_fixture("eudract_recruitment_start_anticipated")

    assert record(dataset, "clinicaltrials_gov", "NCT03953456")["start_date"]["type"] == "anticipated"
    assert flags_for(dataset, "clinicaltrials_gov", "NCT03953456", RULE) == []


def test_eudract_retrospective_registration_uses_the_recruitment_start_and_states_its_basis(run_fixture):
    # 2017-003194-33 (GB only): entered in EudraCT 2017-08-30.
    # Results recruitment start 2017-08-02: Aug 2 -> Aug 30 = 28 days after start.
    # (The stand-in, GB max(CA 2017-09-22, EC 2017-10-03) = 2017-10-03, would give -34 days.)
    dataset = run_fixture("eudract_recruitment_start")

    [flag] = flags_for(dataset, "eudract", "2017-003194-33", "retrospective_registration")
    assert flag["registration_lag_days"] == 28
    assert flag["values"] == {
        "registration_date": "2017-08-30",
        "start_date": "2017-08-02",
        "start_date_type": "actual",
        "start_date_basis": RECRUITMENT_BASIS,
        "study_type": "interventional",
    }
    assert record(dataset, "eudract", "2017-003194-33")["inferred_start_date"]["date"] == "2017-10-03"
