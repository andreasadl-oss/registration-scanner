"""The lookup reads IDs in typed text the way the linker reads them in secondary ID fields."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from registration_scanner import site
from registration_scanner.linker import referenced_ids

COMMON_JS = Path(site.__file__).parent / "static" / "common.js"

CASES = {
    "2010-000003-11": ["2010-000003-11"],
    "2010-000003-11-DE": ["2010-000003-11"],
    "EudraCT 2010-000003-11": ["2010-000003-11"],
    "eudract: 2010\u2013000003\u201311": ["2010-000003-11"],
    "nct01234567": ["NCT01234567"],
    "NCT01234567 and 2010-000003-11": ["2010-000003-11", "NCT01234567"],
    # A CTIS number, with or without its version suffix, which is left out.
    "2022-500001-11-00": ["2022-500001-11"],
    "2022\u2013500001\u201311": ["2022-500001-11"],
    "EU CT 2022-500001-11-01": ["2022-500001-11"],
    "DRKS00000001": ["DRKS00000001"],
    "drks-ID: 00000001": ["DRKS00000001"],
    "ISRCTN12345678": ["ISRCTN12345678"],
    "isrctn 12345678": ["ISRCTN12345678"],
    # Neither: a hyphen in front, digits joined on, a number without its prefix.
    "2022-500001-1100": [],
    "EudraCT-2018-000412-31": [],
    "12010-000003-11": [],
    "NCT012345678": [],
    "ISRCTN123456789": [],
    "DRKS000000012": [],
    "12345678": [],
}


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_lookup_and_linker_read_the_same_ids():
    script = COMMON_JS.read_text() + (
        ";console.log(JSON.stringify(JSON.parse(process.argv[1]).map(referencedIds)))"
    )
    done = subprocess.run(
        ["node", "-e", script, json.dumps(list(CASES))], capture_output=True, text=True, check=True
    )
    found = [sorted(ids) for ids in json.loads(done.stdout)]

    assert dict(zip(CASES, found)) == CASES
    assert {text: sorted(referenced_ids(text)) for text in CASES} == CASES
