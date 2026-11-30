"""Does espeak-ng read "<number>. <word>" as an ordinal when it is one, and only then? Corpus in data/ordinals.

Two scores:

- lower case: every "<number>. <word>" before a lower-case word in the corpus. In edited Turkish text that is an
  ordinal ("19. yüzyıl", "3. oldu"), so the target is the ordinal reading. Weighted by occurrences.
- capitalised: a labelled random sample of the cases before a capitalised word. Most are ordinals ("3. Lig"), the
  rest are mostly a year or page number that ends a reference ("Wiley, 2003. ISBN"), which must stay a cardinal. A
  reader that turns every capitalised case into an ordinal gets the second group wrong, so both groups are scored.
  List markers, track and chess move numbers can be read either way and are not scored.

Each case is read without its context ("3. Lig"), as a rule inside espeak-ng would see it.

  python eval/ordinals.py --espeak /path/to/espeak-ng/build --label espeak-upstream
"""

import argparse
import csv
import re
from pathlib import Path

from common import ROOT, data_hash, write_run
from espeak import Espeak

CORPUS = "data/ordinals/occurrences.tsv"
SAMPLE = "data/ordinals/capitalised_sample.tsv"
TRAILING = re.compile(r"[^\wçğıöşüâîûÇĞİÖŞÜÂÎÛ]+$")


def read_tsv(path: str) -> list[dict]:
    with open(ROOT / path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))  # contexts contain quotes


def bare(word: str) -> str:
    return TRAILING.sub("", word)


def is_ordinal_reading(full: str, alone: str) -> bool:
    """`full` is "<number>. <word>" in -x mnemonics, `alone` the word by itself.

    Every Turkish ordinal suffix (-ıncı/-inci/-uncu/-üncü) is [ndZ] + vowel, stressed: "ndZ'". Only the part before
    the word is checked, so a word that itself contains "ndZ'" does not count.
    """
    prefix = full[: -len(alone)] if alone and full.endswith(alone) else full
    return "ndZ'" in prefix


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--espeak", type=Path, required=True, help="espeak-ng build directory")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()
    engine = Espeak(args.espeak)

    def ordinal(number: str, word: str) -> bool:
        return is_ordinal_reading(engine.mnemonics(f"{number}. {word}"), engine.mnemonics(word))

    lower: dict[tuple[str, str], int] = {}
    for r in read_tsv(CORPUS):
        word = bare(r["next_word"])
        if word[:1].islower():
            lower[(r["number"], word)] = lower.get((r["number"], word), 0) + 1
    lower_failures = [{"id": f"{n}. {w}", "count": c} for (n, w), c in sorted(lower.items()) if not ordinal(n, w)]
    total = sum(lower.values())

    sample = [r for r in read_tsv(SAMPLE) if r["label"] in ("ordinal", "cardinal")]  # "either" is not scored
    cap_failures = []
    by_label = {}
    for r in sample:
        want = r["label"] == "ordinal"
        got = ordinal(r["number"], bare(r["next_word"]))
        stats = by_label.setdefault(r["label"], {"total": 0, "passed": 0})
        stats["total"] += 1
        stats["passed"] += got == want
        if got != want:
            cap_failures.append({"id": r["id"], "case": f"{r['number']}. {r['next_word']}", "label": r["label"]})

    suites = {
        "lower_case": {
            "data": data_hash(CORPUS),
            "total": total,
            "passed": total - sum(f["count"] for f in lower_failures),
            "failures": lower_failures,
        },
        "capitalised": {
            "data": data_hash(SAMPLE),
            "total": len(sample),
            "passed": len(sample) - len(cap_failures),
            "by_label": by_label,
            "failures": cap_failures,
        },
    }
    for name, s in suites.items():
        print(f"{args.label} {name}: {s['passed']}/{s['total']}", s.get("by_label", ""))
    write_run("ordinals", args.label, engine.describe(), suites)


if __name__ == "__main__":
    main()
