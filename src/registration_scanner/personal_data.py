"""Personal and contact data removed from registry payloads before they are stored.

Nothing the pipeline reads is removed. Every stored payload (snapshots written
by `sources.store`, the spike snapshot, test fixtures) goes through `strip`, so
no names, e-mail addresses, telephone or fax numbers of people or contact
points are kept. `scripts/strip_personal_data.py` applies it to a snapshot or
fixture directory on disk; data/README.md lists the removed fields for the
data notice.

Removed, per registry:

- ClinicalTrials.gov (API v2 JSON): the `CTGOV_REMOVED` paths. That is every
  contact and official (`centralContacts`, `overallOfficials`), the site list
  (`locations`, which holds per-site contacts; facilities and places are not
  used), the responsible-party investigator's name and title, the results'
  point of contact, the unposted-results responsible party, and the citation
  text of references (author lists; each reference keeps its PMID and type).
- EU Clinical Trials Register protocol text: every field of section B.5
  ("Contact point designated by the sponsor"): organisation and functional
  name, address, telephone, fax and e-mail, with their continuation lines.
- EU Clinical Trials Register results XML (`<trialInformation>`): the
  `<publicContact>` and `<scientificContact>` elements of each sponsor
  (contact name, organisation, e-mail, telephone, fax).
- DRKS record page: everything except the `DRKS_KEPT` sections, and any e-mail
  address inside those. The page holds people's names in several places
  (addresses, funders, ethics committee, publications, free texts), so the
  rule lists what is kept rather than what is removed.
- ISRCTN record XML: everything except the `ISRCTN_KEPT` elements, and any
  e-mail address inside those. As on DRKS pages, people are named outside the
  contact elements too (the plain English summary names the main contact).
- CTIS record JSON: everything except the `CTIS_KEPT` paths, and any e-mail
  address inside those. Contacts, site investigators and free texts are left out.

The function is pure and deterministic, and stripping a stripped payload
changes nothing.
"""

from __future__ import annotations

import copy
import re
from typing import Callable

from .normaliser.eudract import FIELD_START

#: ClinicalTrials.gov paths removed (dotted, from the payload root; `[]` is every list item).
CTGOV_REMOVED = (
    "protocolSection.contactsLocationsModule.centralContacts",
    "protocolSection.contactsLocationsModule.overallOfficials",
    "protocolSection.contactsLocationsModule.locations",
    "protocolSection.sponsorCollaboratorsModule.responsibleParty.investigatorFullName",
    "protocolSection.sponsorCollaboratorsModule.responsibleParty.investigatorTitle",
    "protocolSection.sponsorCollaboratorsModule.responsibleParty.oldNameTitle",
    "resultsSection.moreInfoModule.pointOfContact",
    "annotationSection.annotationModule.unpostedAnnotation.unpostedResponsibleParty",
    "protocolSection.referencesModule.references[].citation",
)

#: EudraCT protocol-text field prefix removed: B.5 and all its sub-fields.
EUDRACT_PROTOCOL_REMOVED = "B.5"
#: EudraCT results XML elements removed (inside each `<sponsor>`).
EUDRACT_RESULTS_REMOVED = ("publicContact", "scientificContact")

#: DRKS record-page sections kept, by heading: the ones the normaliser reads.
DRKS_KEPT = (
    "Organizational Data",
    "Study Design",
    "Recruitment period and number of participants",
    "Further identification numbers",
)

#: ISRCTN record elements kept: the ones the normaliser reads.
ISRCTN_KEPT = ("isrctn", "externalRefs", "primaryStudyDesign", "recruitmentStart")

_PART_ONE = "authorizedApplication.authorizedPartI"
#: CTIS paths kept (as `CTGOV_REMOVED`): the ones the normaliser reads.
CTIS_KEPT = (
    "ctNumber",
    "startDateEU",
    "trialRegion",
    "authorizedApplication.eudraCt.isTransitioned",
    "authorizedApplication.eudraCt.eudraCtCode",
    "authorizedApplication.applicationInfo[].type",
    "authorizedApplication.applicationInfo[].submissionDate",
    "authorizedApplication.applicationInfo[].decisionDate",
    f"{_PART_ONE}.rowCountriesInfo",
    f"{_PART_ONE}.trialDetails.clinicalTrialIdentifiers.secondaryIdentifyingNumbers",
    f"{_PART_ONE}.trialDetails.trialInformation.trialDuration.estimatedRecruitmentStartDate",
)

# A blank line, a line that starts a field (the normaliser's rule) or a
# "Sponsor 2" line ends a removed field's continuation lines.
_NEXT_SPONSOR = re.compile(r"^Sponsor \d+$")
_REMOVED_FIELD = re.compile(r"^" + re.escape(EUDRACT_PROTOCOL_REMOVED) + r"(?:[.\s]|$)")
_RESULTS_ELEMENT = re.compile(
    r"[ \t\r\n]*<(" + "|".join(EUDRACT_RESULTS_REMOVED) + r")(?:\s[^>]*)?(?:/>|>.*?</\1>)",
    re.DOTALL,
)
_DRKS_SECTION = re.compile(r"<h([34])\b[^>]*>\s*([^<]*?)\s*</h\1>.*?(?=<h[1-6]\b|\Z)", re.DOTALL)
_ISRCTN_ROOT = re.compile(r"<trial\b[^>]*>")
_ISRCTN_ELEMENT = re.compile(r"<(" + "|".join(ISRCTN_KEPT) + r")(?:\s[^>]*)?(?:/>|>.*?</\1>)", re.DOTALL)
# An e-mail address, also with "@" or an apostrophe as a character reference, or written "x (at) y (dot) de".
_APOSTROPHE = r"(?:['\u2019]|&(?:apos|rsquo|#0*39|#x0*27);)"
_AT = r"(?:@|&(?:commat|#0*64|#x0*40);|\s*[(\[{]\s*at\s*[)\]}]\s*)"
_DOT = r"(?:\.|\s*[(\[{]\s*dot\s*[)\]}]\s*)"
_EMAIL = re.compile(
    rf"(?<![\w.%+-])[\w.%+-]+(?:{_APOSTROPHE}[\w.%+-]+)*{_AT}[\w-]+(?:{_DOT}[\w-]+)*{_DOT}\w{{2,}}", re.IGNORECASE
)


def _remove(node, keys: list[str]) -> None:
    """Remove the path `keys` (a "[]" key is every item of a list) wherever it exists."""
    key, rest = keys[0], keys[1:]
    if key == "[]":
        for item in node if isinstance(node, list) else ():
            _remove(item, rest)
    elif isinstance(node, dict) and key in node:
        if rest:
            _remove(node[key], rest)
        else:
            del node[key]


def _keep(node, paths: list[list[str]]):
    """Only the parts of `node` that `paths` name (see `_remove`); absent paths stay absent."""
    if [] in paths:
        return node
    if isinstance(node, list):
        return [_keep(item, [rest for key, *rest in paths if key == "[]"]) for item in node]
    if not isinstance(node, dict):
        return node
    kept = {}
    for name, value in node.items():
        below = [rest for key, *rest in paths if key == name]
        if below:
            kept[name] = _keep(value, below)
    return kept


def _without_emails(node):
    if isinstance(node, dict):
        return {key: _without_emails(value) for key, value in node.items()}
    if isinstance(node, list):
        return [_without_emails(item) for item in node]
    return _EMAIL.sub("", node) if isinstance(node, str) else node


def strip_protocol_text(text: str) -> str:
    """EudraCT protocol text without the B.5 fields; every other line verbatim."""
    kept, removing = [], False
    for line in text.splitlines(keepends=True):
        bare = line.strip()
        if _REMOVED_FIELD.match(bare):
            removing = True
        elif not bare or FIELD_START.match(bare) or _NEXT_SPONSOR.match(bare):
            removing = False
        if not removing:
            kept.append(line)
    return "".join(kept)


def strip_results_xml(xml: str) -> str:
    """A results `<trialInformation>` excerpt without sponsor contact elements."""
    return _RESULTS_ELEMENT.sub("", xml)


def strip_drks_page(html: str) -> str:
    """The `DRKS_KEPT` sections of a DRKS record page, each verbatim from its heading to its last field."""
    kept = []
    for m in _DRKS_SECTION.finditer(html):
        section, end, _ = m.group(0).rpartition("</dd>")
        if m.group(2) in DRKS_KEPT and end:
            kept.append(_EMAIL.sub("", section + end) + "\n")
    return "".join(kept)


def strip_isrctn_xml(xml: str) -> str:
    """An ISRCTN record's `<trial>` element with only the `ISRCTN_KEPT` elements, each verbatim."""
    root = _ISRCTN_ROOT.search(xml).group(0)
    kept = (_EMAIL.sub("", m.group(0)) for m in _ISRCTN_ELEMENT.finditer(xml))
    return "\n".join((root, *kept, "</trial>")) + "\n"


def _paths(dotted: tuple[str, ...]) -> list[list[str]]:
    return [path.replace("[]", ".[]").split(".") for path in dotted]


def _strip_ctgov(payload: dict) -> dict:
    for path in _paths(CTGOV_REMOVED):
        _remove(payload, path)
    return payload


def _strip_ctis(payload: dict) -> dict:
    return _without_emails(_keep(payload, _paths(CTIS_KEPT)))


def _strip_eudract(payload: dict) -> dict:
    protocols = payload.get("protocols")
    if isinstance(protocols, dict):
        payload["protocols"] = {cc: strip_protocol_text(t) for cc, t in protocols.items()}
    results = payload.get("results")
    if isinstance(results, dict) and isinstance(results.get("trialInformation"), str):
        results["trialInformation"] = strip_results_xml(results["trialInformation"])
    return payload


def _strip_drks(payload: dict) -> dict:
    return {**payload, "html": strip_drks_page(payload["html"])}


def _strip_isrctn(payload: dict) -> dict:
    return {**payload, "xml": strip_isrctn_xml(payload["xml"])}


#: Every registry whose payloads may be stored, with its rules (see module doc). Each function
#: gets a payload it may change.
STRIPPERS: dict[str, Callable[[dict], dict]] = {
    "clinicaltrials_gov": _strip_ctgov,
    "ctis": _strip_ctis,
    "drks": _strip_drks,
    "eudract": _strip_eudract,
    "isrctn": _strip_isrctn,
}


def strip(registry: str, payload: dict) -> dict:
    """A copy of a raw payload without personal and contact data (see module doc).

    A registry without rules is an error, so that no payload is stored unstripped.
    """
    if registry not in STRIPPERS:
        raise ValueError(f"No personal-data rules for registry {registry!r}: add them to STRIPPERS")
    return STRIPPERS[registry](copy.deepcopy(payload))
