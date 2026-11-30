"""Score Home Assistant's Turkish intent matching on data/intents/ha_tr.tsv.

Uses the parser of an OHF-Voice/intents checkout (eval/ha_parse.py, run with that checkout's Python), so the same
file scores upstream and a branch.

  python eval/ha_intents.py --intents /path/to/intents --python /path/to/its/venv/python --label ha-upstream
"""

import argparse
import csv
import json
import subprocess
from pathlib import Path

from common import ROOT, data_hash, git_commit, write_run

INTENTS = "data/intents/ha_tr.tsv"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--intents", type=Path, required=True, help="OHF-Voice/intents checkout")
    p.add_argument("--python", required=True, help="python with the intents repo's requirements")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()

    with open(ROOT / INTENTS, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    out = subprocess.run(
        [args.python, str(ROOT / "eval/ha_parse.py"), "tr"],
        cwd=args.intents,
        input=json.dumps([r["sentence"] for r in rows]),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    got = [g or "none" for g in json.loads(out)]

    failures, by_origin = [], {}
    for r, intent in zip(rows, got, strict=True):
        ok = intent == r["expected_intent"]
        stats = by_origin.setdefault(r["origin"], {"total": 0, "passed": 0})
        stats["total"] += 1
        stats["passed"] += ok
        if not ok:
            failures.append(
                {"id": r["id"], "sentence": r["sentence"], "expected": r["expected_intent"], "got": intent}
            )
    suites = {
        "intents": {
            "data": data_hash(INTENTS),
            "total": len(rows),
            "passed": len(rows) - len(failures),
            "by_origin": by_origin,
            "failures": failures,
        }
    }
    print(f"{args.label}: {suites['intents']['passed']}/{len(rows)}  {by_origin}")
    write_run("ha", args.label, {"name": "OHF-Voice/intents", "commit": git_commit(args.intents)}, suites)


if __name__ == "__main__":
    main()
