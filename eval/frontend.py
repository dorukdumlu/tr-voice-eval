"""Score a phonemizer front end (espeak-ng, which Piper uses) on the number, assistant, banking, money and date/time
suites.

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
BANKING = "data/banking/formats.tsv"
MONEY = "data/money/sentences.tsv"
DATETIME = "data/datetime/sentences.tsv"
SUFFIXES = "data/suffixes/cases.tsv"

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
    suites = {"numbers": (NUMBERS, numbers)}
    for name, path in (("assistant", ASSISTANT), ("banking", BANKING), ("money", MONEY), ("datetime", DATETIME)):
        with open(ROOT / path, encoding="utf-8") as fh:
            rows = csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)  # sentences may start with a quote
            suites[name] = (path, [(r["id"], r["written"], r["spoken"].split("|")) for r in rows])
    return suites


def load_suffixes() -> dict:
    with open(ROOT / SUFFIXES, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    return {
        f"suffixes_{split}": [(r["id"], r["written"], r["spoken"]) for r in rows if r["split"] == split]
        for split in ("dev", "test", "thousands")
    }


def score_suffixes(engine: Espeak, items: list) -> tuple[list, dict]:
    """A case passes when the phonemes match the reading ("dördü", not "dörtü") and the suffix is part of the last
    word, not a word of its own ("dörde", not "dört e"): the output has as many words as the number read alone."""
    failures, by_check = [], {"sounds": {"total": 0, "passed": 0}, "one_word": {"total": 0, "passed": 0}}
    for item_id, written, spoken in items:
        got = engine.ipa(written)
        sounds = key(got) == key(engine.ipa(spoken))
        one_word = len(got.split()) == len(engine.ipa(written.split("'")[0]).split())
        for name, ok in (("sounds", sounds), ("one_word", one_word)):
            by_check[name]["total"] += 1
            by_check[name]["passed"] += ok
        if not (sounds and one_word):
            failures.append({"id": item_id, "written": written, "spoken": spoken, "got": got})
    return failures, by_check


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
    for suite, items in load_suffixes().items():
        failures, by_check = score_suffixes(engine, items)
        suites[suite] = {
            "data": data_hash(SUFFIXES),
            "total": len(items),
            "passed": len(items) - len(failures),
            "by_label": by_check,
            "failures": failures,
        }
        print(f"{args.label} {suite}: {suites[suite]['passed']}/{suites[suite]['total']}", by_check)
    write_run("frontend", args.label, engine.describe(), suites)


if __name__ == "__main__":
    main()
