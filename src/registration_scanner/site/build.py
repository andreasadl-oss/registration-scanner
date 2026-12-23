"""Build the static site. All links are relative, so it works under any path."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import Environment, PackageLoader, StrictUndefined

from . import download, listing, lookup, pages, record_page, wording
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
            "text": wording.registry_text(registry),
            "fetched": (data["sources"].get(registry, {}).get("fetched_at") or "")[:10] or None,
        }
        for registry in registries
    ]


def _environment(data: dict, sources: list[dict]) -> Environment:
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
        nav=pages.NAV,
        notice=wording.NOTICE,
        is_inferred=wording.is_inferred,
        modifications=wording.MODIFICATIONS,
        record_path=record_path,
        registry_text=wording.registry_text,
        rule_text=wording.rule_text,
        snapshot_date=data["snapshot_date"],
        sources=sources,
    )
    return env


def _write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(content, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text, encoding="utf-8")


def build_site(data: dict, out: Path | str) -> int:
    """Write the site for a Flag dataset into `out`; returns the number of record pages."""
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"{out} is not empty; pages of an older build would stay in the site")
    sources = _sources(data)
    env = _environment(data, sources)
    flags = record_page.flags_by_record(data["flags"])
    shown = [r for r in data["records"] if record_page.has_page(r, flags)]

    shutil.copytree(_STATIC, out / "static", dirs_exist_ok=True)
    pages.write(env, out)
    record_page.write(env, out, shown, flags)
    _write_json(out / "data" / "list.json", listing.list_data(shown, flags))
    _write_json(out / "data" / "flags.json", download.download_data(data, shown, sources))
    for name, shard in lookup.lookup_shards(data["records"], {record_page.key(r) for r in shown}).items():
        _write_json(out / "lookup" / f"{name}.json", shard)
    return len(shown)


def run(dataset_path: Path | str, out: Path | str) -> int:
    return build_site(json.loads(Path(dataset_path).read_text(encoding="utf-8")), out)
