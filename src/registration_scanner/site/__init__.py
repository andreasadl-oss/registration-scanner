"""The static site: Flag dataset in -> directory of static files out.

`build.build_site` is the entry point. No Flag logic lives here: the site shows
what the dataset says.

    pages.py        top-level pages and the nav, in one list
    record_page.py  which records get a page, and what it shows
    listing.py      data/list.json, rendered by static/list.js
    lookup.py       lookup/NNN.json, read by static/lookup.js
    download.py     data/flags.json.gz, the published Flag dataset
    coverage.py     the registries on the coverage page
    report.py       the "report an error" link
    content/        hand-check results and corrections: JSON files people edit
    wording.py      names and texts for rules, fields and registries
    paths.py        where record pages live
"""

from .build import build_site, run

__all__ = ["build_site", "run"]
