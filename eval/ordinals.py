"""Does espeak-ng read "<number>. <word>" as an ordinal when it is one, and only then? Corpus in data/ordinals.

Three scores:

- lower case: every "<number>. <word>" before a lower-case word in the corpus. In edited Turkish text that is
  nearly always an ordinal ("19. yüzyıl", "3. oldu"), so the target is the ordinal reading, except for the cases
  listed in data/ordinals/lower_case_labels.tsv: a page number, page range or year that ends a reference before a
  lower-case word ("21–49. internet üzerinden", "1990. s. 110", "2015. doi:..."), which must stay a cardinal, and two
  that can be read either way, which are not scored. Weighted by occurrences. Each case is read on its own
  ("3. kat").
- capitalised: a labelled random sample of the cases before a capitalised word. Most are ordinals ("3. Lig"), the
  rest are mostly a year or page number that ends a reference ("Academic Press, 2003. ISBN"), which must stay a
  cardinal. A reader that turns every capitalised case into an ordinal gets the second group wrong, so both groups
  are scored. List markers, track and chess move numbers can be read either way and are not scored.
- capitalised_test: a second labelled sample, held out. Rules for capitalised cases were written against the first
  sample only; this one is for reporting.

Capitalised cases are read with the text before them, up to 40 characters from the corpus context, because whether
"2003. ISBN" ends a sentence depends on what precedes it ("Press, 2003." or "5080-5084."). The number counts as read
as an ordinal when the text with the dot has more ordinal suffixes than the same text without it.

  python eval/ordinals.py --espeak /path/to/espeak-ng/build --label espeak-upstream
"""

import argparse
import csv
import re
from pathlib import Path

from common import ROOT, data_hash, write_run
from espeak import Espeak

CORPUS = "data/ordinals/occurrences.tsv"
LOWER_CASE_LABELS = "data/ordinals/lower_case_labels.tsv"
SAMPLES = {
    "capitalised": "data/ordinals/capitalised_sample.tsv",
    "capitalised_test": "data/ordinals/capitalised_test.tsv",
}
TRAILING = re.compile(r"[^\wçğıöşüâîûÇĞİÖŞÜÂÎÛ]+$")
# every Turkish ordinal suffix (-ıncı/-inci/-uncu/-üncü) is [ndZ] + a stressed vowel in -x mnemonics
ORDINAL_SUFFIX = "ndZ'"


def read_tsv(path: str) -> list[dict]:
    with open(ROOT / path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))  # contexts contain quotes


def bare(word: str) -> str:
    return TRAILING.sub("", word)


def is_ordinal_reading(full: str, alone: str) -> bool:
    """`full` is "<number>. <word>" in -x mnemonics, `alone` the word by itself. Only the part before the word is
    checked, so a word that itself contains the suffix does not count."""
    prefix = full[: -len(alone)] if alone and full.endswith(alone) else full
    return ORDINAL_SUFFIX in prefix


def left_context(r: dict, width: int = 40) -> str:
    """Up to `width` characters before the case, starting at a word boundary. The case sits near index 80 of the
    context window; where it occurs twice in the window, the nearer one is it."""
    c, case = r["context"], f"{r['number']}. {r['next_word']}"
    starts = [i for i in range(len(c)) if c.startswith(case, i)]
    i = min(starts, key=lambda i: abs(i - 80))
    left = c[max(0, i - width) : i]
    if i > width and " " in left:
        left = left[left.index(" ") + 1 :]  # drop a cut word
    return left


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--espeak", type=Path, required=True, help="espeak-ng build directory")
    p.add_argument("--label", required=True, help="name of this system in the results")
    p.add_argument("--samples", default=",".join(SAMPLES), help="capitalised samples to score, comma separated")
    args = p.parse_args()
    engine = Espeak(args.espeak)

    lower: dict[tuple[str, str], int] = {}
    for r in read_tsv(CORPUS):
        word = bare(r["next_word"])
        if word[:1].islower():
            lower[(r["number"], word)] = lower.get((r["number"], word), 0) + 1
    labels = {(r["number"], r["word"]): r["label"] for r in read_tsv(LOWER_CASE_LABELS)}
    lower_failures, lower_by_label = [], {}
    for (n, w), c in sorted(lower.items()):
        label = labels.get((n, w), "ordinal")
        if label == "either":
            continue
        got = is_ordinal_reading(engine.mnemonics(f"{n}. {w}"), engine.mnemonics(w))
        stats = lower_by_label.setdefault(label, {"total": 0, "passed": 0})
        stats["total"] += c
        if got == (label == "ordinal"):
            stats["passed"] += c
        else:
            lower_failures.append({"id": f"{n}. {w}", "count": c, "label": label})
    total = sum(s["total"] for s in lower_by_label.values())
    suites = {
        "lower_case": {
            "data": data_hash(CORPUS) + "+" + data_hash(LOWER_CASE_LABELS),
            "total": total,
            "passed": total - sum(f["count"] for f in lower_failures),
            "by_label": dict(sorted(lower_by_label.items(), key=lambda kv: kv[0] != "ordinal")),
            "failures": lower_failures,
        }
    }

    for name in args.samples.split(","):
        sample = [r for r in read_tsv(SAMPLES[name]) if r["label"] in ("ordinal", "cardinal")]  # "either": unscored
        failures, by_label = [], {}
        for r in sample:
            left, n, w = left_context(r), r["number"], bare(r["next_word"])
            with_dot = engine.mnemonics(f"{left}{n}. {w}").count(ORDINAL_SUFFIX)
            without = engine.mnemonics(f"{left}{n} {w}").count(ORDINAL_SUFFIX)
            want, got = r["label"] == "ordinal", with_dot > without
            stats = by_label.setdefault(r["label"], {"total": 0, "passed": 0})
            stats["total"] += 1
            stats["passed"] += got == want
            if got != want:
                failures.append({"id": r["id"], "case": f"{left}[{n}. {r['next_word']}]", "label": r["label"]})
        suites[name] = {
            "data": data_hash(SAMPLES[name]),
            "total": len(sample),
            "passed": len(sample) - len(failures),
            "by_label": by_label,
            "failures": failures,
        }

    for name, s in suites.items():
        print(f"{args.label} {name}: {s['passed']}/{s['total']}", s.get("by_label", ""))
    write_run("ordinals", args.label, engine.describe(), suites)


if __name__ == "__main__":
    main()
