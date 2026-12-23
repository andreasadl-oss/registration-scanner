"""Build the static site. All links are relative, so it works under any path."""

from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import Environment, PackageLoader, StrictUndefined

from ..measures import MANDATE_YEAR
from ..registries import registry_name
from . import content, coverage, download, listing, lookup, pages, record_page, report, wording
from .paths import record_path

_STATIC = Path(__file__).parent / "static"


def _http_url(url: str | None) -> str | None:
    """`url` if it is an http(s) link, else None: URLs are data and could be `javascript:`."""
    return url if url and urlsplit(url).scheme in ("http", "https") else None


def _sources(data: dict) -> list[dict]:
    """The registries in the dataset, with their attribution and fetch date."""
    registries = sorted({*data["sources"], *(r["registry"] for r in data["records"])})
    return [
        {
            "registry": registry,
            "text": wording.registry_text(registry),
            "fetched": (data["sources"].get(registry, {}).get("fetched_at") or "")[:10] or None,
        }
        for registry in registries
    ]


def _environment(data: dict, sources: list[dict], withheld: list[str]) -> Environment:
    env = Environment(
        loader=PackageLoader("registration_scanner.site"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.update(
        http_url=_http_url,
        field_name=wording.field_name,
        humanise=wording.humanise,
        value=wording.value,
    )
    env.globals.update(
        amount=wording.amount,
        document_url=report.document_url,
        mandate_year=MANDATE_YEAR,
        nav=pages.NAV,
        notice=wording.NOTICE,
        is_inferred=wording.is_inferred,
        modifications=wording.MODIFICATIONS,
        record_path=record_path,
        registry_name=registry_name,
        report_url=report.report_url,
        rule_text=wording.rule_text,
        rule_texts=wording.RULES,
        snapshot_date=data["snapshot_date"],
        withheld=withheld,
        sources=sources,
        unused_registration_date=wording.unused_registration_date,
        unreadable_dates=wording.unreadable_dates,
    )
    return env


def _write_json(path: Path, data: dict) -> None:
    """Write compact JSON, gzipped if the path ends in .gz (without a timestamp, so a rebuild is identical)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    path.write_bytes(gzip.compress(body, mtime=0) if path.suffix == ".gz" else body)


def build_site(
    data: dict,
    out: Path | str,
    hand_checks: Path | str = content.HAND_CHECKS_FILE,
    corrections: Path | str = content.CORRECTIONS_FILE,
    only_hand_checked: bool = False,
) -> int:
    """Write the site for a Flag dataset into `out`; returns the number of record pages.

    `hand_checks` and `corrections` are files in the formats `content` describes.
    With `only_hand_checked`, Flags of rules without a published hand-check are left out of every
    page and file, and the site says which. The public site is built this way.
    """
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty; pages of an older build would stay in the site")
    withheld: list[str] = []
    if only_hand_checked:
        published = content.published_rules(hand_checks)
        withheld = [rule for rule in wording.RULES if rule not in published]
        data = {**data, "flags": [f for f in data["flags"] if f["rule"] in published]}
    sources = _sources(data)
    env = _environment(data, sources, withheld)
    flags = record_page.flags_by_record(data["flags"])
    shown = [r for r in data["records"] if record_page.has_page(r, flags)]
    shown_keys = {record_page.key(r) for r in shown}
    page_content = {
        "hand_checks": content.load_hand_checks(hand_checks),
        "corrections": content.load_corrections(corrections),
        "coverage": coverage.coverage(data, sources),
        "shown": shown_keys,
    }

    shutil.copytree(_STATIC, out / "static", dirs_exist_ok=True)
    pages.write(env, out, page_content)
    record_page.write(env, out, shown, flags)
    _write_json(out / "data" / "list.json", listing.list_data(shown, flags))
    _write_json(out / download.PATH, download.download_data(data, shown, sources, withheld))
    for name, shard in lookup.lookup_shards(data["records"], shown_keys).items():
        _write_json(out / "lookup" / f"{name}.json", shard)
    return len(shown)


def run(dataset_path: Path | str, out: Path | str, **options) -> int:
    return build_site(json.loads(Path(dataset_path).read_text(encoding="utf-8")), out, **options)
