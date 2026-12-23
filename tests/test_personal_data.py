"""Stored payloads carry no personal or contact data (data/README.md, "Modifications")."""

import json
import re
from pathlib import Path

import pytest
from registration_scanner.personal_data import STRIPPERS, strip
from registration_scanner.sources import SOURCES, store

FIXTURES = Path(__file__).parent / "fixtures"
# The pipeline's output, not a registry payload: `strip` has no rules for it.
DERIVED = FIXTURES / "site_dataset" / "flags.json"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class _Source:
    def __init__(self, name):
        self.name = name

    def source_info(self):
        return {}


def test_no_fixture_holds_personal_or_contact_data():
    paths = sorted(FIXTURES.rglob("*.json"))
    assert paths
    for path in paths:
        text = path.read_text()
        assert not EMAIL.search(text), path
        if path.name != "manifest.json" and path != DERIVED:
            payload = json.loads(text)
            assert strip(path.parent.name, payload) == payload, path




def test_every_registry_source_has_a_stripper():
    assert set(STRIPPERS) == set(SOURCES)


def test_a_payload_of_a_registry_without_a_stripper_is_not_stored(tmp_path):
    with pytest.raises(ValueError, match="new_registry"):
        store(_Source("new_registry"), [("X1", {"contact": "A Person"})], tmp_path)
    assert list(tmp_path.rglob("X1*")) == []


@pytest.mark.parametrize(
    "address",
    [
        "o'brien@example.ie",
        "o&#39;brien@example.ie",
        "o&apos;brien@example.ie",
        "a.person&#64;example.de",
        "a.person&#x40;example.de",
        "a.person&commat;example.de",
        "a.person (at) example.de",
        "a.person[at]example.co.uk",
        "a.person (at) example (dot) de",
    ],
)
def test_every_way_of_writing_an_email_address_is_removed(tmp_path, address):
    page = f"<h3>Study Design</h3><dl><dt>Purpose:</dt><dd>EX-1 {address}, see 'EX-2'</dd></dl>"

    store(_Source("drks"), [("DRKS09900001", {"drks_id": "DRKS09900001", "html": page})], tmp_path)

    stored = json.loads((tmp_path / "drks" / "DRKS09900001.json").read_text())
    assert stored["html"] == "<h3>Study Design</h3><dl><dt>Purpose:</dt><dd>EX-1 , see 'EX-2'</dd>\n"


def test_store_removes_contacts_and_keeps_everything_else(tmp_path):
    ctgov = {
        "protocolSection": {
            "identificationModule": {"nctId": "NCT09900001"},
            "contactsLocationsModule": {
                "centralContacts": [{"name": "A Person", "email": "a.person@example.org", "phone": "+1 555 0100"}],
                "overallOfficials": [{"name": "B Person", "role": "PRINCIPAL_INVESTIGATOR"}],
                "locations": [{"facility": "Site", "contacts": [{"name": "C Person"}]}],
            },
            "sponsorCollaboratorsModule": {
                "responsibleParty": {"type": "PRINCIPAL_INVESTIGATOR", "investigatorFullName": "B Person"},
            },
            "referencesModule": {"references": [{"pmid": "1", "type": "RESULT", "citation": "Person B. Title."}]},
        },
        "resultsSection": {"moreInfoModule": {"pointOfContact": {"title": "Dr B Person", "email": "b@example.org"}}},
    }
    protocol = (
        "B.1.1 Name of Sponsor: Sponsor Ltd\r\n"
        "B.5 Contact point designated by the sponsor for further information on the trial\r\n"
        "B.5.1 Name of organisation: Sponsor Ltd\r\n"
        "B.5.2 Functional name of contact point: Trial desk\r\n"
        "B.5.3 Address:\r\n"
        "B.5.3.1 Street Address: 1 Road\r\n"
        "second address line\r\n"
        "B.5.4 Telephone number: +44 20 0000 0000\r\n"
        "B.5.6 E-mail: desk@example.org\r\n"
        "Sponsor 2\r\n"
        "\r\n"
        "N. Date of Competent Authority Decision: 2019-01-02\r\n"
    )
    results = (
        "<trialInformation>\n  <sponsors>\n    <sponsor>\n      <organisationName>Sponsor Ltd</organisationName>\n"
        "      <publicContact>\n        <emailAddress>desk@example.org</emailAddress>\n      </publicContact>\n"
        "      <scientificContact/>\n    </sponsor>\n  </sponsors>\n</trialInformation>"
    )
    eudract = {"eudract_number": "2019-000001-01", "protocols": {"GB": protocol}, "results": {"trialInformation": results}}

    store(_Source("clinicaltrials_gov"), [("NCT09900001", ctgov)], tmp_path)
    store(_Source("eudract"), [("2019-000001-01", eudract)], tmp_path)

    stored = json.loads((tmp_path / "clinicaltrials_gov" / "NCT09900001.json").read_text())
    assert stored["protocolSection"]["contactsLocationsModule"] == {}
    assert stored["protocolSection"]["sponsorCollaboratorsModule"]["responsibleParty"] == {"type": "PRINCIPAL_INVESTIGATOR"}
    assert stored["protocolSection"]["referencesModule"]["references"] == [{"pmid": "1", "type": "RESULT"}]
    assert stored["resultsSection"]["moreInfoModule"] == {}
    assert stored["protocolSection"]["identificationModule"] == {"nctId": "NCT09900001"}

    stored = json.loads((tmp_path / "eudract" / "2019-000001-01.json").read_text())
    assert stored["protocols"]["GB"] == (
        "B.1.1 Name of Sponsor: Sponsor Ltd\r\n"
        "Sponsor 2\r\n"
        "\r\n"
        "N. Date of Competent Authority Decision: 2019-01-02\r\n"
    )
    assert stored["results"]["trialInformation"] == (
        "<trialInformation>\n  <sponsors>\n    <sponsor>\n      <organisationName>Sponsor Ltd</organisationName>\n"
        "    </sponsor>\n  </sponsors>\n</trialInformation>"
    )
    assert not EMAIL.search(json.dumps(stored))


def test_store_keeps_only_the_drks_sections_the_pipeline_reads(tmp_path):
    kept = (
        "<h3>Organizational Data</h3>\n</div><dl><dt>DRKS-ID:</dt>\n<dd>DRKS09900001</dd>",
        '<h4>Recruitment period and number of participants</h4><dl><dt>Actual study start date:</dt>\n'
        '<dd><span class="withLineBreak">2019-03-04</span>\n</dd>',
        "<h3>Further identification numbers</h3><dl><dt>Other secondary IDs:</dt>\n<dd>EX-1 - </dd>",
    )
    page = (
        "<main><form><h3>DRKS09900001</h3></form><h2>Title by A Person</h2>\n"
        f"<div>{kept[0]}</dl></div>\n"
        "<h3>Brief summary in lay language</h3><p>Call A Person, +49 30 0000</p>\n"
        f"<div>{kept[1]}</dl></div>\n"
        "<h3>Addresses</h3>\n<h4>Contact for Public Queries\n\t</h4><dl><dt>Address:</dt><dd><div>Dr. A Person</div></dd>\n"
        '<dt>Telephone:</dt><dd>+49 30 0000</dd><dd><a href="mailto:a.person@example.org">Contact per E-Mail</a></dd></dl>\n'
        f"{kept[2].replace('EX-1 - ', 'EX-1 - a.person@example.org')}</dl>\n"
        "<h3>Publication of study results</h3><dl><dd>Person A. Title.</dd></dl></main>"
    )

    store(_Source("drks"), [("DRKS09900001", {"drks_id": "DRKS09900001", "html": page})], tmp_path)

    stored = json.loads((tmp_path / "drks" / "DRKS09900001.json").read_text())
    assert stored == {"drks_id": "DRKS09900001", "html": "\n".join(kept) + "\n"}
    assert strip("drks", stored) == stored


def test_store_keeps_only_the_isrctn_elements_the_pipeline_reads(tmp_path):
    root = '<trial lastUpdated="2026-01-15T10:00:00.1Z" publicIdentifierCanonical="ISRCTN09900001">'
    kept = (
        '<isrctn dateAssigned="2019-03-20T10:20:30.1Z">09900001</isrctn>',
        "<externalRefs>\n      <eudraCTNumber/>\n      <secondaryNumbers>\n\t"
        '<secondaryNumber numberType="Protocol serial number">EX-1 </secondaryNumber>\n      </secondaryNumbers>\n    </externalRefs>',
        "<primaryStudyDesign>Interventional</primaryStudyDesign>",
        "<recruitmentStart>2019-03-04T00:00:00.000Z</recruitmentStart>",
    )
    record = (
        f"<fullTrial>\n  {root}\n    {kept[0]}\n"
        "    <trialDescription><title>Title</title><plainEnglishSummary>Who is the main contact?\n"
        "A Person, a.person@example.org</plainEnglishSummary></trialDescription>\n"
        f"    {kept[1].replace('EX-1 ', 'EX-1 a.person@example.org')}\n"
        f"    <trialDesign><studyDesign>Trial by A Person</studyDesign>{kept[2]}</trialDesign>\n"
        "    <participants><trialCentres><trialCentre><name>Site</name></trialCentre></trialCentres>\n"
        f"      {kept[3]}</participants>\n  </trial>\n"
        "  <contact><forename>A</forename><surname>Person</surname><contactDetails><telephone>+44 20 0000</telephone>\n"
        "  <email>a.person@example.org</email></contactDetails></contact>\n"
        "  <sponsor><organisation>Sponsor</organisation></sponsor>\n</fullTrial>"
    )

    store(_Source("isrctn"), [("ISRCTN09900001", {"isrctn_id": "ISRCTN09900001", "xml": record})], tmp_path)

    stored = json.loads((tmp_path / "isrctn" / "ISRCTN09900001.json").read_text())
    assert stored == {"isrctn_id": "ISRCTN09900001", "xml": "\n".join((root, *kept, "</trial>")) + "\n"}
    assert strip("isrctn", stored) == stored


def test_store_keeps_only_the_ctis_fields_the_pipeline_reads(tmp_path):
    contact = {"functionalName": "A Person", "functionalEmailAddress": "a.person@example.org", "telephone": "+49 30 0000"}
    numbers = {"nctNumber": {"id": 1, "number": "NCT09900001"}, "additionalRegistries": []}
    duration = {"estimatedRecruitmentStartDate": "2024-09-01", "estimatedEndDate": "2028-06-30"}
    record = {
        "ctNumber": "2024-599900-10-00",
        "ctStatus": "Authorised",
        "startDateEU": "2024-09-10",
        "decisionDate": "2024-08-20T11:25:08.731",
        "trialRegion": "Both",
        "trialRegionCode": 3,
        "authorizedApplication": {
            "authorizedPartI": {
                "trialDetails": {
                    "clinicalTrialIdentifiers": {
                        "fullTitle": "Trial by A Person",
                        "secondaryIdentifyingNumbers": {
                            **numbers,
                            "whoUniversalTrialNumber": {"id": 2, "number": "a.person@example.org"},
                        },
                    },
                    "trialInformation": {"trialDuration": duration, "trialObjective": {"mainObjective": "Ask A Person"}},
                },
                "rowCountriesInfo": [{"name": "Mexico", "isoAlpha2Code": "MX"}],
                "sponsors": [{"publicContacts": [contact], "scientificContacts": [contact]}],
            },
            "authorizedPartsII": [{"trialSites": [{"personInfo": {"firstName": "A", "lastName": "Person"}}]}],
            "applicationInfo": [{"type": "INITIAL", "submissionDate": "2024-05-02", "decisionDate": "2024-08-20", "decisions": [{"comment": "A Person"}]}],
            "eudraCt": {"isTransitioned": True, "eudraCtCode": "2018-009995-18"},
        },
        "documents": [{"title": "CV A Person"}],
    }

    store(_Source("ctis"), [("2024-599900-10-00", record)], tmp_path)

    stored = json.loads((tmp_path / "ctis" / "2024-599900-10-00.json").read_text())
    assert stored == {
        "ctNumber": "2024-599900-10-00",
        "startDateEU": "2024-09-10",
        "trialRegion": "Both",
        "authorizedApplication": {
            "authorizedPartI": {
                "trialDetails": {
                    "clinicalTrialIdentifiers": {
                        "secondaryIdentifyingNumbers": {**numbers, "whoUniversalTrialNumber": {"id": 2, "number": ""}}
                    },
                    "trialInformation": {"trialDuration": {"estimatedRecruitmentStartDate": "2024-09-01"}},
                },
                "rowCountriesInfo": [{"name": "Mexico", "isoAlpha2Code": "MX"}],
            },
            "applicationInfo": [{"type": "INITIAL", "submissionDate": "2024-05-02", "decisionDate": "2024-08-20"}],
            "eudraCt": {"isTransitioned": True, "eudraCtCode": "2018-009995-18"},
        },
    }
    assert strip("ctis", stored) == stored
