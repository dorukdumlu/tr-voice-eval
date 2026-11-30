"""Score a phonemizer front end (espeak-ng, which Piper uses) on the number and assistant suites.

A sentence passes when the phonemes of the written text equal the phonemes of an accepted spoken form. Stress,
word boundaries and a few allophones are ignored: espeak-ng picks different allophones in number mode and in word
mode ("iki" is [ici] as a number, [ikɪ] as a word), which is not a reading error.

  python eval/frontend.py --espeak /path/to/espeak-ng/build --label upstream
"""

import argparse
import csv
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOPHONES = str.maketrans(
    {"c": "k", "ɟ": "ɡ", "ø": "y", "ɪ": "i", "ʊ": "u", "ɛ": "e", "ɔ": "o", "ɫ": "l", "ɾ": "r", "æ": "e", "ː": None}
)


def load_suites():
    with open(ROOT / "data/numbers/sentences.tsv", encoding="utf-8") as fh:
        numbers = [
            (r["id"], r["written"], [r["spoken"]])
            for r in csv.DictReader(fh, delimiter="\t")
            if r["status"] == "scored"
        ]
    with open(ROOT / "data/assistant/formats.tsv", encoding="utf-8") as fh:
        assistant = [
            (f"{i:02d} {r['category']}", r["written"], r["spoken"].split("|"))
            for i, r in enumerate(csv.DictReader(fh, delimiter="\t"), 1)
        ]
    return {"numbers": numbers, "assistant": assistant}


class Espeak:
    def __init__(self, build_dir: Path):
        self.exe = str(build_dir / "src/espeak-ng")
        self.env = dict(os.environ, ESPEAK_DATA_PATH=str(build_dir))

    def ipa(self, text: str) -> str:
        out = subprocess.run(
            [self.exe, "-v", "tr", "-q", "--ipa", text], env=self.env, capture_output=True, text=True, check=True
        ).stdout
        return " ".join(out.split())


def key(ipa: str) -> str:
    return re.sub(r"[ˈˌ\s_‿|-]", "", ipa).translate(ALLOPHONES)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--espeak", type=Path, required=True, help="espeak-ng build directory")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()

    engine = Espeak(args.espeak)
    out_dir = ROOT / "results/runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for suite, items in load_suites().items():
        failures = []
        for item_id, written, spoken in items:
            got = engine.ipa(written)
            if key(got) not in {key(engine.ipa(s)) for s in spoken}:
                failures.append({"id": item_id, "written": written, "spoken": spoken[0], "got": got})
        summary[suite] = {"total": len(items), "passed": len(items) - len(failures)}
        with open(out_dir / f"frontend_{args.label}_{suite}_failures.json", "w", encoding="utf-8") as fh:
            json.dump(failures, fh, ensure_ascii=False, indent=1)
        print(f"{args.label} {suite}: {summary[suite]['passed']}/{summary[suite]['total']}")
    with open(out_dir / f"frontend_{args.label}.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)


if __name__ == "__main__":
    main()
