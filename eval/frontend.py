"""Score a phonemizer front end (espeak-ng, which Piper uses) on the number and assistant suites.

A sentence passes when the phonemes of the written text equal the phonemes of an accepted spoken form. Stress,
word boundaries and a few allophones are ignored: espeak-ng picks different allophones in number mode and in word
mode ("iki" is [ici] as a number, [ikɪ] as a word), which is not a reading error.

  python eval/frontend.py --espeak /path/to/espeak-ng/build --label espeak-upstream
"""

import argparse
import csv
import re
from pathlib import Path

from common import ROOT, data_hash, write_run
from espeak import Espeak

NUMBERS = "data/numbers/sentences.tsv"
ASSISTANT = "data/assistant/formats.tsv"

# Allophones espeak-ng chooses differently for the same word in number mode and in word mode, and length.
ALLOPHONES = str.maketrans(
    {"c": "k", "ɟ": "ɡ", "ø": "y", "ɪ": "i", "ʊ": "u", "ɛ": "e", "ɔ": "o", "ɫ": "l", "ɾ": "r", "æ": "e", "ː": None}
)


def key(ipa: str) -> str:
    """What two readings must share to count as the same: no stress, no word or syllable boundaries, no allophones."""
    return re.sub(r"[ˈˌ\s_‿|-]", "", ipa).translate(ALLOPHONES)


def load_suites() -> dict:
    with open(ROOT / NUMBERS, encoding="utf-8") as fh:
        numbers = [
            (r["id"], r["written"], r["spoken"].split("|"))
            for r in csv.DictReader(fh, delimiter="\t")
            if r["status"] == "scored"
        ]
    with open(ROOT / ASSISTANT, encoding="utf-8") as fh:
        assistant = [(r["id"], r["written"], r["spoken"].split("|")) for r in csv.DictReader(fh, delimiter="\t")]
    return {"numbers": (NUMBERS, numbers), "assistant": (ASSISTANT, assistant)}


def score(engine: Espeak, items: list) -> list:
    failures = []
    for item_id, written, spoken in items:
        got = engine.ipa(written)
        if key(got) not in {key(engine.ipa(s)) for s in spoken}:
            failures.append({"id": item_id, "written": written, "spoken": spoken[0], "got": got})
    return failures


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--espeak", type=Path, required=True, help="espeak-ng build directory")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()

    engine = Espeak(args.espeak)
    suites = {}
    for suite, (path, items) in load_suites().items():
        failures = score(engine, items)
        suites[suite] = {
            "data": data_hash(path),
            "total": len(items),
            "passed": len(items) - len(failures),
            "failures": failures,
        }
        print(f"{args.label} {suite}: {suites[suite]['passed']}/{suites[suite]['total']}")
    write_run("frontend", args.label, engine.describe(), suites)


if __name__ == "__main__":
    main()
