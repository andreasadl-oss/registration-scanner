"""The site built from records of all five registries, through the pipeline."""

import gzip
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from html_page import Page
from registration_scanner import site as site_package
from registration_scanner.cli import main

FIXTURES = Path(__file__).parent / "fixtures"
STATIC = Path(site_package.__file__).parent / "static"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """The CTIS, DRKS and ISRCTN fixtures as one snapshot; between them they hold all five registries."""
    tmp = tmp_path_factory.mktemp("registries")
    sources = {}
    for name in ("ctis_records", "drks_records", "isrctn_records"):
        shutil.copytree(FIXTURES / name, tmp / "snapshot", dirs_exist_ok=True)
        manifest = json.loads((FIXTURES / name / "manifest.json").read_text())
        sources |= manifest["sources"]
    (tmp / "snapshot" / "manifest.json").write_text(json.dumps({**manifest, "sources": sources}))
    assert main(["run", str(tmp / "snapshot"), str(tmp / "flags.json")]) == 0
    assert main(["site", "build", str(tmp / "flags.json"), str(tmp / "site")]) == 0
    return tmp / "site"


@pytest.mark.parametrize(
    "path, name, url",
    [
        ("clinicaltrials_gov/NCT09000001", "ClinicalTrials.gov", "https://clinicaltrials.gov/study/NCT09000001"),
        (
            "eudract/2018-009995-18",
            "EU Clinical Trials Register",
            "https://www.clinicaltrialsregister.eu/ctr-search/search?query=2018-009995-18",
        ),
        ("isrctn/ISRCTN09000001", "ISRCTN", "https://www.isrctn.com/ISRCTN09000001"),
        ("drks/DRKS09000001", "DRKS", "https://drks.de/search/en/trial/DRKS09000001"),
        ("ctis/2024-599901-11-00", "CTIS", "https://euclinicaltrials.eu/ctis-public/view/2024-599901-11-00"),
    ],
)
def test_a_record_of_every_registry_has_a_page_with_its_registry_and_source(site, path, name, url):
    page = Page(site / f"records/{path}.html")

    assert f"Registry Record in {name}." in page.text
    assert url in page.links


def test_coverage_page_and_list_name_all_five_registries(site):
    coverage = Page(site / "coverage.html")
    names = {"ClinicalTrials.gov", "EU Clinical Trials Register", "ISRCTN", "DRKS", "CTIS"}

    for name in names:
        assert f"{name}: " in coverage.parts["covered"].text
        assert f"{name}: " not in coverage.parts["uncovered"].text
    listed = json.loads((site / "data" / "list.json").read_text())
    assert {r["name"] for r in listed["registries"]} == names


def test_every_local_link_leads_to_a_file(site):
    for path in site.rglob("*.html"):
        for href in Page(path).links:
            if not href.startswith(("http://", "https://")):
                assert (path.parent / (href.split("#")[0] or path.name)).resolve().is_file(), f"{href} on {path.name}"


def test_no_text_ranks_records(site):
    # ADR 0001, for the texts and dates of the other registries too.
    for path in site.rglob("*.*"):
        body = path.read_bytes()
        text = (gzip.decompress(body) if path.suffix == ".gz" else body).decode().lower()
        for word in ("priority", "suspicio", "risk", "score"):
            assert word not in text, f"{word} in {path.name}"


# Runs the page's own scripts: types an ID, submits, and prints where the page goes or what it says.
_HARNESS = """
const fs = require("fs");
const [root, typed] = process.argv.slice(1);
let submit;
const result = { textContent: "", replaceChildren(...nodes) { this.textContent = nodes.map(String).join(""); } };
const node = () => ({ parts: [], append(...p) { this.parts.push(...p); },
  toString() { return this.parts.map(String).join("") || this.textContent; } });
globalThis.document = {
  createElement: node,
  getElementById: (id) => id === "lookup"
    ? { elements: { id: { value: typed } }, addEventListener: (_, handler) => { submit = handler; } }
    : result,
};
let opened = null;
globalThis.location = { assign: (path) => { opened = path; } };
globalThis.fetch = async (path) => ({ ok: true, json: async () => JSON.parse(fs.readFileSync(`${root}/${path}`)) });
"""


def look_up(site: Path, typed: str) -> dict:
    script = _HARNESS + "".join((STATIC / name).read_text() for name in ("common.js", "lookup.js")) + (
        ";submit({ preventDefault() {} });"
        "setTimeout(() => console.log(JSON.stringify({ opened, said: result.textContent })), 50);"
    )
    done = subprocess.run(["node", "-e", script, str(site), typed], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
@pytest.mark.parametrize(
    "typed, page",
    [
        ("NCT09000001", "clinicaltrials_gov/NCT09000001"),
        ("2018-009995-18", "eudract/2018-009995-18"),
        ("ISRCTN09000001", "isrctn/ISRCTN09000001"),
        ("isrctn 09000001", "isrctn/ISRCTN09000001"),
        ("DRKS09000001", "drks/DRKS09000001"),
        ("DRKS-ID: 09000001", "drks/DRKS09000001"),
        ("2024-599901-11-00", "ctis/2024-599901-11-00"),
        # Its usual form elsewhere, and the number of an earlier version of the same trial.
        ("2024-599901-11", "ctis/2024-599901-11-00"),
        ("EU CT 2024\u2013599903\u201313\u201300", "ctis/2024-599903-13-01"),
    ],
)
def test_lookup_opens_the_page_of_a_record_of_every_registry(site, typed, page):
    assert look_up(site, typed)["opened"] == f"records/{page}.html"


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
@pytest.mark.parametrize(
    "typed, said",
    [
        # Publishes no comparable start and was submitted before it started: no Flag.
        ("2024-599902-12", "2024-599902-12 is in this snapshot. This site shows no Flag on it."),
        ("ISRCTN99999999", "ISRCTN99999999 is not in this snapshot, so it was not checked."),
    ],
)
def test_lookup_says_what_it_knows_of_a_record_without_a_page(site, typed, said):
    assert look_up(site, typed) == {"opened": None, "said": f"{said} "}


def test_a_transitioned_ctis_trial_does_not_read_as_giving_no_registration_date(site):
    # CTIS does publish a first submission: the day of the transition (ADR 0002).
    page = Page(site / "records/ctis/2024-599903-13-01.html")
    assert "Registration date not used: CTIS gives the day of the transition from EudraCT" in page.text

    data = json.loads((site / "data" / "list.json").read_text())
    [row] = [dict(zip(data["fields"], row)) for row in data["rows"] if "2024-599903-13-01" in row]
    assert row["registration_date"] == {
        "unreadable": "not used: CTIS gives the day of the transition from EudraCT"
    }


def test_methods_page_describes_the_dates_and_ids_of_every_registry(site):
    methods = Page(site / "methods.html")

    for part in ("registration-date", "start-date", "links"):
        for name in ("ClinicalTrials.gov", "EudraCT", "ISRCTN", "DRKS", "CTIS"):
            assert f"{name}:" in methods.parts[part].text or f"{name}," in methods.parts[part].text, (part, name)
    # A CTIS start is actual, but not always comparable (ADR 0002).
    assert "CTIS" in methods.parts["start_date_conflict-method"].text
    # A future ISRCTN start is a plan.
    assert "those with no type are included" not in methods.parts["implausible_value"].text
    assert "ISRCTN" in methods.parts["implausible_value-method"].text


def test_coverage_page_says_which_start_dates_are_never_compared(site):
    biases = Page(site / "coverage.html").parts["biases"].text

    assert "ISRCTN" in biases and "CTIS" in biases
