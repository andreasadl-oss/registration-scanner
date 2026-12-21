"""Spike (issues #11, #24): the numbers for the spike report, from a snapshot.

    PYTHONPATH=src python3 scripts/spike_report.py data/snapshots/spike-2026-12-20 > numbers.md

Runs the pipeline on the snapshot and prints Markdown tables: per-field usability over
Linked pairs, the rate of every Flag on each side of the Link, the start-date Conflict Flags
(published actual starts only, ADR 0002), and how the EudraCT authorisation stand-in and
the results recruitment start compare with CT.gov's start. Reads only the snapshot (no
network). EudraCT payloads need their `results` (scripts/spike_fetch_eudract_results.py).
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from registration_scanner import linker, pipeline
from registration_scanner.dates import DateType, Precision, difference, shared_precision
from registration_scanner.normaliser import normalise_snapshot
from registration_scanner.normaliser.eudract import (
    CA_DECISION,
    EC_OPINION,
    RECRUITMENT_START_BASIS,
    _date,
    parse_protocol,
)
from registration_scanner.snapshot import Snapshot

CTGOV, EUDRACT = "clinicaltrials_gov", "eudract"


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else f"{n}/0 (-)"


def date_profile(dates: list) -> dict[str, int]:
    c = Counter()
    for d in dates:
        if d is None:
            c["missing or unreadable"] += 1
            continue
        c["parses"] += 1
        c[f"precision {d.precision.value}"] += 1
        c[f"type {d.type.value if d.type else 'none'}"] += 1
    return c


def proxy_source(payload: dict) -> str:
    """Which published date supplied the earliest-country start proxy."""
    best = None
    for cc, text in sorted(payload.get("protocols", {}).items()):
        fields = parse_protocol(text)
        ca, ec = _date(fields, CA_DECISION, []), _date(fields, EC_OPINION, [])
        options = [(d, name) for d, name in ((ca, "CA decision"), (ec, "EC opinion")) if d]
        if not options:
            continue
        country = max(options, key=lambda o: o[0].as_date())
        if len(options) == 2 and ca.as_date() == ec.as_date():
            country = (country[0], "CA decision = EC opinion")
        if best is None or country[0].as_date() < best[0].as_date():
            best = country
    return best[1] if best else "none"


def results_section(w, eu_payloads: dict, pair_keys: list, by_ref: dict) -> None:
    """EudraCT results' actual recruitment start vs CT.gov (measured in #11, used since #24)."""
    n = len(pair_keys)
    with_results = [k for k in pair_keys if (eu_payloads[k[1][1]].get("results") or {}).get("trialInformation")]
    dated = {k: by_ref[k[1]].start_date for k in pair_keys
             if by_ref[k[1]].start_date_basis == RECRUITMENT_START_BASIS}
    w("\n## EudraCT results: actual start date of recruitment\n")
    w(f"- Linked pairs whose EudraCT trial has a results XML: {pct(len(with_results), n)}")
    w(f"- ... with `recruitmentStartDate`: {pct(len(dated), n)} of Linked pairs ({pct(len(dated), len(with_results))} of those with results)")
    w(f"- Of those dates, on the 1st of a month: {pct(sum(d.day == 1 for d in dated.values()), len(dated))}")
    stand_in = [k for k in dated if by_ref[k[1]].inferred_start_date]
    before = sum(dated[k].as_date() < by_ref[k[1]].inferred_start_date.as_date() for k in stand_in)
    w(f"- Recruitment start before the earliest EU authorisation stand-in: {pct(before, len(stand_in))}")

    def agree(a, b):
        p = shared_precision(a, b)
        return difference(a, b, p) == 0

    def compare(title, keys):
        w(f"\n{title}\n")
        w("| EudraCT date compared with CT.gov start | pairs | agree at shared precision | share |")
        w("|---|---|---|---|")
        for label, get in (("results recruitment start", lambda k: dated[k]),
                           ("authorisation stand-in", lambda k: by_ref[k[1]].inferred_start_date)):
            ks = [k for k in keys if get(k) is not None]
            hits = sum(agree(by_ref[k[0]].start_date, get(k)) for k in ks)
            w(f"| {label} | {len(ks)} | {hits} | {100 * hits / len(ks):.0f}% |" if ks else f"| {label} | 0 | - | - |")

    base = [k for k in dated if by_ref[k[0]].start_date is not None]
    actual = [k for k in base if by_ref[k[0]].start_date.type is DateType.ACTUAL]
    compare("Pairs with a recruitment start, CT.gov start typed actual:", actual)
    compare("Pairs with a recruitment start, any CT.gov start (actual, untyped or anticipated):", base)
    months = Counter()
    for k in base:
        a, b = by_ref[k[0]].start_date, dated[k]
        months[(a.year - b.year) * 12 + (a.month - b.month)] += 1
    w("\nCT.gov start minus results recruitment start, calendar months: " +
      ", ".join(f"{m:+d}: {c}" for m, c in sorted(months.items())))


def main() -> int:
    root = Path(sys.argv[1])
    snap = Snapshot.open(root)
    data = pipeline.build_dataset(root)
    records = normalise_snapshot(snap)
    by_ref = {(r.registry, r.id): r for r in records}
    links = linker.link(records)
    selection = json.loads((root / "selection.json").read_text())
    eu_payloads = {p["eudract_number"]: p for p in snap.payloads(EUDRACT)}

    pairs: dict[tuple, set] = {}
    for link in links:
        a, b = sorted((link.source, link.target), key=lambda r: r.registry)
        pairs.setdefault(((a.registry, a.id), (b.registry, b.id)), set()).add(
            "CT.gov secondary ID" if link.source.registry == CTGOV else "EudraCT A.5.2"
        )
    pair_keys = sorted(pairs)
    n_pairs = len(pair_keys)
    ct_linked = sorted({k[0] for k in pair_keys})
    eu_linked = sorted({k[1] for k in pair_keys})
    ct_all = [r for r in records if r.registry == CTGOV]

    out = []
    w = out.append
    w("## Sample\n")
    w(f"- Frame: {selection['frame_size']} CT.gov studies; eligible (well-formed non-CTIS EudraCT number): {selection['eligible_size']}; step {selection['step']}")
    w(f"- CT.gov studies fetched: {len(ct_all)}")
    w(f"- EudraCT numbers named in their secondary IDs: {len(selection['eudract_numbers_requested'])}; "
      f"not in the EU Clinical Trials Register: {len(selection['eudract_numbers_not_in_register'])}; "
      f"fetched: {len(eu_payloads)}")
    w(f"- Linked pairs: {n_pairs} ({len(ct_linked)} CT.gov records, {len(eu_linked)} EudraCT records)")
    sides = Counter(" + ".join(sorted(v)) for v in pairs.values())
    for k, v in sides.most_common():
        w(f"  - Linked via {k}: {pct(v, n_pairs)}")
    countries = [len(p["protocols"]) for p in eu_payloads.values()]
    w(f"- EudraCT country protocols per trial: median {sorted(countries)[len(countries)//2]}, total {sum(countries)}")
    a5 = sum(1 for p in eu_payloads.values() for t in p["protocols"].values() if "A.5" in t)
    w(f"- Country protocol texts containing any A.5 line: {pct(a5, sum(countries))}")
    ct_types = Counter((by_ref[k].study_type.value if by_ref[k].study_type else "none") for k in ct_linked)
    w(f"- CT.gov study type among Linked: {dict(ct_types)}\n")

    w("## Field usability over Linked pairs\n")
    fields = {
        "CT.gov registration date (first submitted)": [by_ref[k[0]].registration_date for k in pair_keys],
        "CT.gov start date": [by_ref[k[0]].start_date for k in pair_keys],
        "EudraCT registration date (first entered, earliest country)": [by_ref[k[1]].registration_date for k in pair_keys],
        "EudraCT start date (recruitment start if posted, else stand-in)": [by_ref[k[1]].start_date for k in pair_keys],
        "EudraCT authorisation stand-in (later of CA/EC, earliest country)": [by_ref[k[1]].inferred_start_date for k in pair_keys],
    }
    for name, dates in fields.items():
        c = date_profile(dates)
        w(f"- **{name}**: " + "; ".join(f"{k} {pct(v, n_pairs)}" for k, v in sorted(c.items())))
    both_day = sum(1 for k in pair_keys if by_ref[k[0]].start_date and by_ref[k[1]].inferred_start_date
                   and by_ref[k[0]].start_date.precision is Precision.DAY)
    w(f"- CT.gov start and stand-in present, CT.gov at day precision: {pct(both_day, n_pairs)}")
    ct = [by_ref[k[0]] for k in pair_keys]
    w(f"- CT.gov primary outcome count reported: {pct(sum(r.primary_outcome_count is not None for r in ct), n_pairs)}")
    w(f"- CT.gov results posted: {pct(sum(bool(r.results_posted) for r in ct), n_pairs)}")
    w(f"- CT.gov primary count in results (of results posted): "
      f"{pct(sum(r.results_primary_outcome_count is not None for r in ct if r.results_posted), sum(bool(r.results_posted) for r in ct))}")
    eu = [by_ref[k[1]] for k in pair_keys]
    def lists(r, prefix):
        return any(sid.type and sid.type.startswith(prefix) for sid in r.secondary_ids)

    w(f"- EudraCT lists a US NCT number (A.5.2, any country): {pct(sum(lists(r, 'a52') for r in eu), n_pairs)}; "
      f"an ISRCTN (A.5.1): {pct(sum(lists(r, 'a51') for r in eu), n_pairs)}")
    w(f"- Unreadable published dates: CT.gov {sum(len(r.unparsed_dates) for r in ct)}, EudraCT {sum(len(r.unparsed_dates) for r in eu)}\n")

    w("## Flag rates\n")
    def flag_key(f):
        if f["rule"] == "implausible_value":
            return f"implausible_value: {f['values'].get('implausibility', f.get('implausibility'))}"
        if f["rule"] == "retrospective_registration":
            tags = []
            if f.get("pre_mandate_study"):
                tags.append("pre-mandate")
            if not f.get("shown_by_default"):
                tags.append("not shown by default")
            return "retrospective_registration" + (f" ({', '.join(tags)})" if tags else "")
        return f["rule"]

    rules = sorted({flag_key(f) for f in data["flags"]} | {
        "retrospective_registration", "implausible_value", "primary_outcome_count_differs", "start_date_conflict"})
    groups = {
        "CT.gov, Linked": (CTGOV, set(ct_linked)),
        "EudraCT, Linked": (EUDRACT, set(eu_linked)),
        "CT.gov, all sampled": (CTGOV, {(CTGOV, r.id) for r in ct_all}),
    }
    w("| Flag | " + " | ".join(groups) + " |")
    w("|---|" + "---|" * len(groups))
    for rule in rules:
        cells = []
        for registry, refs in groups.values():
            hit = {(ref["registry"], ref["id"]) for f in data["flags"] if flag_key(f) == rule
                   for ref in f["records"] if ref["registry"] == registry} & refs
            cells.append(pct(len(hit), len(refs)))
        w(f"| {rule} | " + " | ".join(cells) + " |")
    states = {}
    for name, (registry, refs) in groups.items():
        recs = [r for r in data["records"] if (r["registry"], r["id"]) in refs]
        states[name] = Counter(r.get("registration_order") or "none" for r in recs)
    for state in sorted({s for c in states.values() for s in c}):
        w(f"| (state) registration_order = {state} | " + " | ".join(
            pct(states[n][state], len(groups[n][1])) for n in groups) + " |")
    w("")

    w("## Start-date Conflict Flags (published actual starts only)\n")
    conflicts = {tuple((r["registry"], r["id"]) for r in f["records"]): f
                 for f in data["flags"] if f["rule"] == "start_date_conflict"}

    def actual(r):
        return r.start_date is not None and r.start_date.type is DateType.ACTUAL

    both_actual = [k for k in pair_keys if actual(by_ref[k[0]]) and actual(by_ref[k[1]])]
    w(f"- CT.gov start typed actual: {pct(sum(actual(by_ref[k[0]]) for k in pair_keys), n_pairs)}; "
      f"EudraCT recruitment start: {pct(sum(actual(by_ref[k[1]]) for k in pair_keys), n_pairs)}")
    w(f"- Pairs with both actual (Conflict Flag computable): {pct(len(both_actual), n_pairs)}")
    w(f"- Conflict Flag raised: {pct(len(conflicts), len(both_actual))} of those ({pct(len(conflicts), n_pairs)} of all Linked pairs)")
    for p in (Precision.DAY, Precision.MONTH):
        ks = [k for k in both_actual if shared_precision(by_ref[k[0]].start_date, by_ref[k[1]].start_date) is p]
        w(f"  - compared at {p.value}: {pct(sum(k in conflicts for k in ks), len(ks))}")
    days = sorted(f["start_date_difference_days"] for f in conflicts.values() if "start_date_difference_days" in f)
    if days:
        w(f"- Day-precision Flags: {len(days)}; differences in days: {', '.join(map(str, days))}")
    for k in sorted(conflicts):
        f = conflicts[k]
        w(f"  - {k[0][1]} / {k[1][1]}: " + " vs ".join(s["start_date"] for s in f["values"]["start_dates"]))

    w("\n## Authorisation stand-in against CT.gov's start (no longer raises Flags)\n")
    comparable = [k for k in pair_keys if by_ref[k[0]].start_date and by_ref[k[1]].inferred_start_date]

    def stand_in_differs(k):
        a, b = by_ref[k[0]].start_date, by_ref[k[1]].inferred_start_date
        return difference(a, b, shared_precision(a, b)) != 0

    differs = {k for k in comparable if stand_in_differs(k)}
    w(f"- Pairs with a CT.gov start and a stand-in: {pct(len(comparable), n_pairs)}")
    w(f"- Differ at the shared precision (the Conflict Flag rate before ADR 0002): {pct(len(differs), len(comparable))} of those ({pct(len(differs), n_pairs)} of all Linked pairs)")

    def table(title, keyfn):
        w(f"\n{title}\n")
        w("| | pairs with both | differ | share |")
        w("|---|---|---|---|")
        tot, hit = Counter(), Counter()
        for k in comparable:
            key = keyfn(k)
            tot[key] += 1
            hit[key] += k in differs
        for key in sorted(tot):
            w(f"| {key} | {tot[key]} | {hit[key]} | {100 * hit[key] / tot[key]:.0f}% |")

    table("By CT.gov start-date type:", lambda k: by_ref[k[0]].start_date.type.value if by_ref[k[0]].start_date.type else "none (not published)")
    table("By shared precision of the comparison:", lambda k: by_ref[k[0]].start_date.precision.value if by_ref[k[0]].start_date.precision is not Precision.YEAR else "year")
    table("By what supplied the EudraCT stand-in (earliest country):", lambda k: proxy_source(eu_payloads[k[1][1]]))

    def gap(k):
        a, b = by_ref[k[0]].start_date, by_ref[k[1]].inferred_start_date
        months = (a.year - b.year) * 12 + ((a.month or 1) - (b.month or 1))
        return months

    def bucket(m):
        if m == 0:
            return "0 (same month)"
        sign = "CT.gov later" if m > 0 else "CT.gov earlier"
        m = abs(m)
        size = "1" if m == 1 else "2-3" if m <= 3 else "4-6" if m <= 6 else "7-12" if m <= 12 else ">12"
        return f"{sign} by {size} months"

    order = ["CT.gov earlier by >12 months", "CT.gov earlier by 7-12 months", "CT.gov earlier by 4-6 months",
             "CT.gov earlier by 2-3 months", "CT.gov earlier by 1 months", "0 (same month)",
             "CT.gov later by 1 months", "CT.gov later by 2-3 months", "CT.gov later by 4-6 months",
             "CT.gov later by 7-12 months", "CT.gov later by >12 months"]
    gaps = Counter(bucket(gap(k)) for k in comparable)
    w("\nDifference CT.gov start minus EudraCT stand-in, in calendar months (all pairs with both, flagged or not):\n")
    w("| difference | pairs |")
    w("|---|---|")
    for key in order:
        if gaps[key]:
            w(f"| {key} | {gaps[key]} |")
    within1 = sum(1 for k in comparable if abs(gap(k)) <= 1)
    w(f"\n- Within one calendar month of each other: {pct(within1, len(comparable))}")
    day_pairs = [k for k in comparable if by_ref[k[0]].start_date.precision is Precision.DAY]
    if day_pairs:
        diffs = sorted(abs(difference(by_ref[k[0]].start_date, by_ref[k[1]].inferred_start_date, Precision.DAY)) for k in day_pairs)
        w(f"- Day-precision pairs: {len(day_pairs)}; median absolute difference {diffs[len(diffs)//2]} days; "
          f"within 30 days {pct(sum(d <= 30 for d in diffs), len(diffs))}")
    results_section(w, eu_payloads, pair_keys, by_ref)
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
