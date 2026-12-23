"""Make a Flag dataset of full-registry size, to measure the site build and the list page.

    python scripts/make_scale_dataset.py flags.json big.json [--records 550000] [--listed 150000]

Records are copies of those in a real Flag dataset (`run SNAPSHOT flags.json`) under made-up
IDs, so text lengths and dates are realistic. Of the listed records, four in five carry
Retrospective Registration (one in seven of these a second Flag as well) and the rest are Order
Undetermined. All others were registered before the start and get no page. One in five is
filed under EudraCT. The output is for measuring only: its records are not registry records.
See docs/site-scale.md.
"""

import argparse
import json
import random
from pathlib import Path

STUDY_TYPES = ["interventional", "observational", "other", None]
STUDY_TYPE_WEIGHTS = [77, 21, 1, 1]
# As the pipeline writes it; the spike snapshot has none to copy.
SECOND_FLAG = {
    "rule": "primary_outcome_count_differs",
    "values": {"primary_outcome_count": 2, "results_primary_outcome_count": 3},
    "description": "2 primary outcomes registered, 3 primary outcomes in posted results",
}


def scale(data: dict, records: int, listed: int) -> dict:
    rng = random.Random(1)
    by_ref = {(r["registry"], r["id"]): r for r in data["records"]}
    late = [f for f in data["flags"] if f["rule"] == "retrospective_registration"]
    undetermined = [r for r in data["records"] if r["registration_order"] == "order_undetermined"]
    plain = next(r for r in data["records"] if r["registration_order"] == "before_start")

    flagged = listed * 4 // 5
    out, flags = [], []
    for i in range(records):
        ref = {"registry": "clinicaltrials_gov" if i % 5 else "eudract", "id": f"NCT{i:08d}"}
        if i < flagged:
            flag = rng.choice(late)
            [source] = flag["records"]
            record = by_ref[source["registry"], source["id"]]
            flags.append({**flag, "records": [ref]})
            if i % 7 == 0:
                flags.append({**SECOND_FLAG, "records": [ref]})
        else:
            record = rng.choice(undetermined) if i < listed else plain
        [study_type] = rng.choices(STUDY_TYPES, STUDY_TYPE_WEIGHTS)
        url = f"https://clinicaltrials.gov/study/{ref['id']}"
        out.append({**record, **ref, "study_type": study_type, "url": url})
    out.sort(key=lambda r: (r["registry"], r["id"]))
    return {**data, "records": out, "links": [], "flags": flags}  # links name the real records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--records", type=int, default=550_000)
    parser.add_argument("--listed", type=int, default=150_000)
    args = parser.parse_args()
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    scaled = scale(data, args.records, args.listed)
    args.output.write_text(json.dumps(scaled, ensure_ascii=False), encoding="utf-8")
