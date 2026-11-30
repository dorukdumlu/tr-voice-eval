"""Score the answers Home Assistant gave in Turkish (recorded by eval/ha/test_tr_responses.py) against
data/responses/ha_tr.tsv.

An answer passes when it equals one of the accepted answers after lower-casing and dropping punctuation: a voice
reads "Perdeler kapatıldı." and "perdeler kapatıldı" the same way.

  docker run --rm -v /path/to/intents:/intents:ro -v "$PWD/eval/ha":/e2e:ro -v /tmp/out:/out python:3.14 \\
      bash /e2e/run.sh test_tr_responses.py
  python eval/ha_responses.py --answers /tmp/out/ha_responses.json --intents /path/to/intents --label ha-upstream
"""

import argparse
import csv
import json
import shutil
from pathlib import Path

from common import ROOT, data_hash, git_commit, write_run
from nemo_tn import plain

EXPECTED = "data/responses/ha_tr.tsv"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--answers", type=Path, required=True, help="JSON written by eval/ha/test_tr_responses.py")
    p.add_argument("--intents", type=Path, required=True, help="the OHF-Voice/intents checkout that answered")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()

    recorded = json.loads(args.answers.read_text(encoding="utf-8"))
    answers = {a["id"]: a for a in recorded["answers"]}
    with open(ROOT / EXPECTED, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    if set(answers) != {r["id"] for r in rows}:
        raise SystemExit("the recorded answers and data/responses/ha_tr.tsv list different cases")

    failures = []
    for r in rows:
        a = answers[r["id"]]
        if a["question"] != r["question"]:
            raise SystemExit(f"{r['id']}: recorded for {a['question']!r}, expected file has {r['question']!r}")
        if plain(a["speech"]) not in {plain(s) for s in r["accepted"].split("|")}:
            failures.append({"id": r["id"], "question": r["question"], "got": a["speech"], "accepted": r["accepted"]})
    suites = {
        "responses": {
            "data": data_hash(EXPECTED),
            "total": len(rows),
            "passed": len(rows) - len(failures),
            "failures": failures,
        }
    }
    print(f"{args.label} responses: {suites['responses']['passed']}/{len(rows)}")
    system = {
        "name": "OHF-Voice/intents",
        "commit": git_commit(args.intents),
        "homeassistant": recorded["homeassistant"],
    }
    write_run("ha_responses", args.label, system, suites)
    # keep what Home Assistant said, so the score can be checked without rerunning it
    (ROOT / "results/answers").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.answers, ROOT / f"results/answers/ha_responses_{args.label}.json")


if __name__ == "__main__":
    main()
