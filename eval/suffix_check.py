"""Score espeak-ng on the labelled sample of the suffix suite: the reading and where the stress falls.

data/suffixes/check_sample.tsv is a sample of data/suffixes/cases.tsv, with forms added by hand, that a native speaker
checked: whether the reading is right and which syllable of the last word carries the stress ("dokuzDAki",
"DÖRTtür", "iKİYle"). A case passes when the sounds match the reading, the suffix is part of the number's last word,
and the stress is on the same syllable.

The stress is counted from the end of the word: espeak-ng joins some number words into one ("on dokuzdaki" is
[ˌondˌokuzdˈaki]), so only the syllables after the stress line up.

  python eval/suffix_check.py --espeak /path/to/espeak-ng/build --label espeak-suffix-solo
"""

import argparse
import csv
from pathlib import Path

from common import ROOT, data_hash, write_run
from espeak import Espeak
from frontend import key

SAMPLE = "data/suffixes/check_sample.tsv"
TURKISH_VOWELS = set("aeıioöuüAEIİOÖUÜ")
IPA_VOWELS = set("aeiouyøœɯɪʊɛɔæɑʏə")


def labelled_from_end(label: str) -> set[int]:
    """Vowels after the stressed one in a label like "dokuzDAki" (1); "ONda|onDA" gives both readings."""
    out = set()
    for form in label.split("|"):
        vowels = [c for c in form if c in TURKISH_VOWELS]
        first = next(i for i, c in enumerate(vowels) if c.isupper())
        out.add(len(vowels) - 1 - first)
    return out


def stressed_from_end(word: str) -> int | None:
    """Vowels after the primary stress in an espeak-ng IPA word; None when the word has none."""
    at = word.rfind("ˈ")
    if at < 0:
        return None
    vowels = [c for c in word[at:] if c in IPA_VOWELS]
    return len(vowels) - 1 if vowels else None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--espeak", type=Path, required=True, help="espeak-ng build directory")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()

    engine = Espeak(args.espeak)
    with open(ROOT / SAMPLE, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    checks = {name: {"total": 0, "passed": 0} for name in ("sounds", "one_word", "stress")}
    failures = []
    for r in rows:
        written = r["written"]
        reading = r["spoken"] if r["reading_ok"] == "e" else r["note"]
        got = engine.ipa(written)
        one_word = len(got.split()) == len(engine.ipa(written.split("'")[0]).split())
        result = {
            "sounds": key(got) == key(engine.ipa(reading)),
            "one_word": one_word,
            "stress": one_word and stressed_from_end(got.split()[-1]) in labelled_from_end(r["stress"]),
        }
        for name, ok in result.items():
            checks[name]["total"] += 1
            checks[name]["passed"] += ok
        if not all(result.values()):
            failures.append(
                {
                    "id": r["id"],
                    "written": written,
                    "stress": r["stress"],
                    "got": got,
                    "failed": [n for n, ok in result.items() if not ok],
                }
            )
    suites = {
        "native_sample": {
            "data": data_hash(SAMPLE),
            "total": len(rows),
            "passed": len(rows) - len(failures),
            "by_label": checks,
            "failures": failures,
        }
    }
    print(f"{args.label}: {len(rows) - len(failures)}/{len(rows)}", checks)
    write_run("suffix_check", args.label, engine.describe(), suites)


if __name__ == "__main__":
    main()
