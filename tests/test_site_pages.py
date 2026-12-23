"""Methods, coverage and corrections pages, and the report link on record pages."""

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from registration_scanner import flags
from registration_scanner.cli import main
from registration_scanner.site.content import published_rules

DATASET = Path(__file__).parent / "fixtures" / "site_dataset" / "flags.json"
_VOID = {"meta", "link", "input", "br", "img", "hr"}


class Sections(HTMLParser):
    """The text and links of a page, whole (`None`) and per element with an id."""

    def __init__(self, path: Path):
        super().__init__()
        self._open: list[str | None] = []
        self._text: dict[str | None, list[str]] = {None: []}
        self.links: dict[str | None, list[str]] = {None: []}
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag not in _VOID:
            self._open.append(attrs.get("id"))
        if tag == "a":
            for section in self._sections():
                self.links.setdefault(section, []).append(attrs["href"])

    def handle_endtag(self, tag):
        self._open.pop()

    def handle_data(self, data):
        for section in self._sections():
            self._text.setdefault(section, []).append(data)

    def _sections(self):
        return {None, *self._open}

    def text(self, section: str | None = None) -> str:
        return " ".join(" ".join(self._text[section]).split())

    def has(self, section: str) -> bool:
        return section in self._text


@pytest.fixture
def build(tmp_path):
    """Build the site, optionally from other content files or another dataset."""

    def _build(dataset: dict | None = None, **content) -> Path:
        source = DATASET
        if dataset is not None:
            source = tmp_path / "flags.json"
            source.write_text(json.dumps(dataset))
        options = []
        for name, data in content.items():
            path = tmp_path / f"{name}.json"
            path.write_text(json.dumps(data))
            options += [f"--{name.replace('_', '-')}", str(path)]
        out = tmp_path / "site"
        assert main(["site", "build", str(source), str(out), *options]) == 0
        return out

    return _build


def engine_rules() -> list[str]:
    """The rules the Flag engine runs, by the name each puts on its Flags."""
    return [sys.modules[rule.__module__].RULE for rule in flags.RULES]


def test_methods_page_describes_every_rule_the_engine_runs(build):
    methods = Sections(build() / "methods.html")

    for rule in engine_rules():
        assert methods.has(rule), f"no methods text for {rule}"
        assert methods.has(f"{rule}-method") and methods.text(f"{rule}-method"), rule


def test_methods_page_states_the_thresholds_and_terms_the_rules_use(build):
    methods = Sections(build() / "methods.html")

    assert "greater than 0" in methods.text("retrospective_registration")
    assert "2005" in methods.text("retrospective_registration")
    assert "1990" in methods.text("implausible_value")
    assert "Order Undetermined" in methods.text("order-undetermined")
    assert "registration_lag_min_days" in methods.text("registration-lag")
    assert "secondary ID" in methods.text("links")
    assert "Actual start date of recruitment" in methods.text("start-date")
    assert "registered on time in another registry" in methods.text("limits")


def test_record_page_and_methods_page_give_the_same_rule_line(build):
    site = build()
    record = (site / "records/clinicaltrials_gov/NCT09000001.html").read_text()
    methods = Sections(site / "methods.html")

    lines = re.findall(r'<p class="rule">Rule: (.*?) <a href="\.\./\.\./methods\.html#(\w+)">', record)
    assert len(lines) == 3
    for line, rule in lines:
        assert line in methods.text(rule)


# Made-up counts, for these tests only.
HAND_CHECK = {
    "rule": "retrospective_registration",
    "date": "2027-02-03",
    "sample": "https://example.org/sample-1",
    "sample_size": 50,
    "real_anomaly": 31,
    "data_error": 12,
    "cannot_tell": 7,
}


def test_no_hand_check_results_ship_yet_and_each_flag_says_so(build):
    methods = Sections(build() / "methods.html")

    for rule in engine_rules():
        assert "Not hand-checked yet" in methods.text(rule)
    assert published_rules() == []


def test_hand_check_results_are_shown_on_their_flag_only(build):
    methods = Sections(build(hand_checks={"hand_checks": [HAND_CHECK]}) / "methods.html")

    text = methods.text("retrospective_registration")
    assert "Not hand-checked yet" not in text
    for shown in ("50 records", "2027-02-03", "31 real anomaly", "12 data error", "7 can't tell"):
        assert shown in text
    assert "https://example.org/sample-1" in methods.links["retrospective_registration"]
    assert "Not hand-checked yet" in methods.text("implausible_value")


def test_published_rules_lists_the_rules_with_a_hand_check(tmp_path):
    path = tmp_path / "checks.json"
    path.write_text(json.dumps({"hand_checks": [HAND_CHECK]}))

    assert published_rules(path) == ["retrospective_registration"]


@pytest.mark.parametrize(
    "change, problem",
    [
        ({"real_anomaly": 32}, "add up"),
        ({"rule": "no_such_rule"}, "no_such_rule"),
        ({"sample_size": 0, "real_anomaly": 0, "data_error": 0, "cannot_tell": 0}, "sample_size"),
        ({"data_error": -12, "real_anomaly": 55}, "data_error"),
        ({"cannot_tell": "7"}, "cannot_tell"),
        ({"date": "February 2027"}, "date"),
        ({"sample": " "}, "sample"),
        ({"note": "x"}, "note"),
    ],
)
def test_a_wrong_hand_check_file_is_refused(tmp_path, change, problem):
    path = tmp_path / "checks.json"
    path.write_text(json.dumps({"hand_checks": [{**HAND_CHECK, **change}]}))

    with pytest.raises(ValueError, match=problem):
        published_rules(path)


def test_a_rule_cannot_have_two_hand_checks(tmp_path):
    path = tmp_path / "checks.json"
    path.write_text(json.dumps({"hand_checks": [HAND_CHECK, HAND_CHECK]}))

    with pytest.raises(ValueError, match="twice"):
        published_rules(path)


def test_corrections_page_says_when_there_are_none(build):
    assert "No corrections yet" in Sections(build() / "corrections.html").text()


def test_corrections_page_lists_the_file_newest_first(build):
    older = {
        "date": "2027-01-05",
        "records": [{"registry": "clinicaltrials_gov", "id": "NCT09000001"}],
        "correction": "The start date shown was read wrongly.",
        "report": "https://github.com/andreasadl-oss/registration-scanner/issues/999",
    }
    newer = {
        "date": "2027-02-06",
        "records": [{"registry": "clinicaltrials_gov", "id": "NCT09999999"}],
        "correction": "<b>Second</b> correction.",
        "report": None,
    }
    page = Sections(build(corrections={"corrections": [older, newer]}) / "corrections.html")

    text = page.text("log")
    assert "No corrections yet" not in page.text()
    assert text.index("2027-02-06") < text.index("2027-01-05")
    assert "The start date shown was read wrongly." in text
    assert "<b>Second</b> correction." in text  # as text
    # NCT09999999 has no page in this build, so it is named but not linked.
    assert "NCT09999999" in text
    assert page.links["log"] == ["records/clinicaltrials_gov/NCT09000001.html", older["report"]]


@pytest.mark.parametrize(
    "change",
    [
        {"date": "5 January"},
        {"correction": ""},
        {"report": "javascript:alert(1)"},
        {"records": ["NCT09000001"]},
        {"records": [{"registry": "clinicaltrials_gov"}]},
        {"reporter": "someone"},
    ],
)
def test_a_wrong_corrections_file_is_refused(build, change):
    entry = {"date": "2027-01-05", "records": [], "correction": "Text.", "report": None}

    with pytest.raises(ValueError, match="corrections entry 1"):
        build(corrections={"corrections": [{**entry, **change}]})


def test_coverage_page_lists_covered_and_uncovered_registries(build):
    page = Sections(build() / "coverage.html")

    covered, uncovered = page.text("covered"), page.text("uncovered")
    assert "ClinicalTrials.gov: 5 records" in covered
    assert "EU Clinical Trials Register: 1 record" in covered
    for registry in ("ISRCTN", "DRKS", "CTIS", "WHO ICTRP"):
        assert registry in uncovered and registry not in covered
    assert "not a complete picture" in page.text()


def test_coverage_follows_the_sources_in_the_dataset(build):
    dataset = json.loads(DATASET.read_text())
    # A dataset without EudraCT but with ISRCTN: each moves to the other list.
    dataset["sources"] = {"isrctn": {}, "clinicaltrials_gov": {}}
    dataset["records"] = [r for r in dataset["records"] if r["registry"] != "eudract"]
    dataset["flags"] = []
    page = Sections(build(dataset) / "coverage.html")

    assert "ISRCTN: 0 records" in page.text("covered")
    assert "ISRCTN" not in page.text("uncovered")
    assert "EU Clinical Trials Register" in page.text("uncovered")


def test_coverage_page_states_the_documented_biases(build):
    biases = Sections(build() / "coverage.html").text("biases")

    # docs/spike-report-2026-12-20.md
    assert "68 of 148" in biases
    assert "37 of the 52" in biases
    assert "phase 1" in biases
    assert "posted results" in biases


FORM = Path(__file__).parents[1] / ".github" / "ISSUE_TEMPLATE" / "record-report.yml"


def test_every_record_page_opens_the_issue_form_with_its_id_filled_in(build):
    dataset = json.loads(DATASET.read_text())
    odd = "2018/01 A&B#1"
    dataset["records"].append({**dataset["records"][0], "id": odd})
    dataset["flags"].append(
        {**dataset["flags"][0], "records": [{"registry": dataset["records"][0]["registry"], "id": odd}]}
    )
    site = build(dataset)

    reported = set()
    for path in (site / "records").rglob("*.html"):
        [link] = [url for url in Sections(path).links[None] if "/issues/new" in url]
        url = urlsplit(link)
        assert url.netloc == "github.com"
        assert url.path == "/andreasadl-oss/registration-scanner/issues/new"
        query = parse_qs(url.query)
        assert query["template"] == [FORM.name]
        reported.add(query["record-id"][0])
    assert reported == {
        "NCT09000001", "NCT09000004", "NCT09000005", "NCT09000006", "2016-000001-11", odd,
    }


def test_the_issue_form_has_the_prefilled_field_the_warning_and_the_triage_label():
    form = FORM.read_text(encoding="utf-8")

    assert re.search(r"^    id: record-id$", form, re.M)  # the link fills it in by this id
    assert re.search(r'^labels: \["needs-triage"\]$', form, re.M)
    assert "public" in form
    assert "personal or patient data" in form


def test_links_to_a_section_of_a_page_have_that_section(build):
    site = build()
    for name in ("methods.html", "coverage.html", "corrections.html"):
        page = Sections(site / name)
        for link in page.links[None]:
            target, _, fragment = link.partition("#")
            if fragment and not target.startswith("https:"):
                assert Sections(site / (target or name)).has(fragment), f"{link} on {name}"
