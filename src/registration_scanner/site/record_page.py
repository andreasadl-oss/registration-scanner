"""Record pages: which records get one, and what it shows.

A record has a page when there is something to show: a Flag, or Order
Undetermined. Each Flag is rendered by `templates/flags/<rule>.html`, or by
`templates/flags/_default.html` for a rule without its own partial.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from jinja2 import Environment

from ..measures import RegistrationOrder
from .paths import record_path


def key(ref: dict) -> tuple[str, str]:
    return ref["registry"], ref["id"]


def flags_by_record(flags: list[dict]) -> dict[tuple[str, str], list[dict]]:
    by_record = defaultdict(list)
    for flag in flags:
        for ref in flag["records"]:
            by_record[key(ref)].append(flag)
    return dict(by_record)


def is_order_undetermined(record: dict) -> bool:
    return record["registration_order"] == RegistrationOrder.ORDER_UNDETERMINED.value


def has_page(record: dict, flags: dict[tuple[str, str], list[dict]]) -> bool:
    return key(record) in flags or is_order_undetermined(record)


def write(env: Environment, out: Path, records: list[dict], flags: dict[tuple[str, str], list[dict]]) -> None:
    template = env.get_template("record.html")
    for record in records:
        path = out / record_path(record)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            template.render(
                root="../../",
                record=record,
                flags=flags.get(key(record), []),
                order_undetermined=is_order_undetermined(record),
            ),
            encoding="utf-8",
        )
