"""Links to the project's GitHub repository, and the "report an error" link of a record page."""

from __future__ import annotations

from urllib.parse import urlencode

REPOSITORY = "https://github.com/andreasadl-oss/registration-scanner"

# .github/ISSUE_TEMPLATE/record-report.yml; GitHub fills in a form field from the query
# parameter named after the field's id.
_FORM = "record-report.yml"
_RECORD_FIELD = "record-id"


def report_url(record: dict) -> str:
    query = {
        "template": _FORM,
        "title": f"Record report: {record['id']}",
        _RECORD_FIELD: record["id"],
    }
    return f"{REPOSITORY}/issues/new?{urlencode(query)}"


def document_url(path: str) -> str:
    """A document of the repository, on its default branch."""
    return f"{REPOSITORY}/blob/main/{path}"
