"""Score Home Assistant's Turkish intent matching on data/intents/ha_tr.tsv.

Uses the parser of an OHF-Voice/intents checkout, so the same file scores upstream and a branch.

  python eval/ha_intents.py --intents /path/to/intents --python /path/to/its/venv/python --label upstream
"""

import argparse
import csv
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--intents", type=Path, required=True, help="OHF-Voice/intents checkout")
    p.add_argument("--python", required=True, help="python with the intents repo's requirements")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()

    with open(ROOT / "data/intents/ha_tr.tsv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    failures, by_origin = [], {}
    for r in rows:
        out = subprocess.run(
            [args.python, "-m", "script.intentfest", "parse", "--language", "tr", "--sentence", r["sentence"]],
            cwd=args.intents,
            capture_output=True,
            text=True,
        ).stdout.strip()
        intent = (json.loads(out).get("intent") if out.startswith("{") else None) or "none"
        ok = intent == r["expected_intent"]
        stats = by_origin.setdefault(r["origin"], {"total": 0, "passed": 0})
        stats["total"] += 1
        stats["passed"] += ok
        if not ok:
            failures.append({**r, "got": intent})
    summary = {"total": len(rows), "passed": len(rows) - len(failures), "by_origin": by_origin}
    out_dir = ROOT / "results/runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"ha_{args.label}.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    with open(out_dir / f"ha_{args.label}_failures.json", "w", encoding="utf-8") as fh:
        json.dump(failures, fh, ensure_ascii=False, indent=1)
    print(f"{args.label}: {summary['passed']}/{summary['total']}  {by_origin}")


if __name__ == "__main__":
    main()
