"""Build data/suffixes/cases.tsv: every "<number>'<suffix>" in the corpus texts, with its reading.

Sources are the texts already in this repository: the contexts of data/ordinals/occurrences.tsv and the sentences of
data/numbers/sentences.tsv. Left out: numbers with three decimals ("66,135'tir"), which in Wikipedia are mostly an
English thousands separator, and the minutes of a time ("09:00'da", "17.30'da"), which are read as a time.

The reading is the number in words with the suffix rebuilt for the last word, the way a Turkish speaker says it:
"4'ü" -> "dördü", "1844'de" -> "bin sekiz yüz kırk dörtte", "100'e" -> "yüze". The suffix is rebuilt with the
inflection module of the Turkish NeMo grammar (NVIDIA/NeMo-text-processing#547), so run this with a Python that has
that grammar and pynini:

  PYTHONPATH=/path/to/NeMo-text-processing python build/suffixes_from_corpus.py > data/suffixes/cases.tsv

Cases are split into dev and test by a fixed seed, half and half. Numbers with a thousands separator ("1.000'den")
were added after that split was used, so they form their own group, "thousands", and do not change it.
"""

import csv
import random
import re
import sys
from collections import Counter
from pathlib import Path

from nemo_text_processing.text_normalization.tr.inflection import SOFTENING, VOWELS, inflect_word, surface_forms

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261201
# "1.000'den", "2.000.000'a": dot-grouped thousands, with an optional decimal part
THOUSANDS = re.compile(r"(?<![\w.,':])([1-9]\d{0,2}(?:\.\d{3})+(?:,\d{1,2})?)['’]([a-zçğıöşü]+)(?![\w'])")
ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def words(n: int) -> list[str]:
    """Turkish cardinal in words, 0 to 999,999,999."""
    if n == 0:
        return ["sıfır"]
    out = []
    millions, n = divmod(n, 1_000_000)
    if millions:
        out += words(millions) + ["milyon"]
    if n == 0:
        return out
    thousands, rest = divmod(n, 1000)
    if thousands:
        out += ([] if thousands == 1 else words(thousands)) + ["bin"]
    hundreds, rest = divmod(rest, 100)
    if hundreds:
        out += ([] if hundreds == 1 else [ONES[hundreds]]) + ["yüz"]
    if rest // 10:
        out.append(TENS[rest // 10])
    if rest % 10:
        out.append(ONES[rest % 10])
    return out


def number_words(written: str) -> list[str]:
    whole, _, decimals = written.partition(",")
    out = words(int(whole.replace(".", "")))
    if decimals:
        out += ["virgül"] + (["sıfır"] if decimals.startswith("0") and len(decimals) > 1 else []) + words(int(decimals))
    return out


def reading(number: str, suffix: str) -> str:
    w = number_words(number)
    archi = surface_forms().get(suffix)
    if archi:
        last = inflect_word(w[-1], archi)
    else:  # not a known suffix: copied as written, softening still applies before a vowel
        stem = SOFTENING.get(w[-1], w[-1]) if suffix[0] in VOWELS else w[-1]
        last = stem + suffix
    return " ".join(w[:-1] + [last])


def main() -> None:
    data = ROOT / "data"
    with open(data / "ordinals/occurrences.tsv", encoding="utf-8") as fh:
        texts = {r["context"] for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)}
    with open(data / "numbers/sentences.tsv", encoding="utf-8") as fh:
        texts |= {r["written"] for r in csv.DictReader(fh, delimiter="\t")}
    # not after ":" or "." and no leading zero: "09:00'da" and "17.30'da" are times, read differently
    pattern = re.compile(r"(?<![\w.,':])([1-9]\d{0,3}(?:,\d{1,2})?|0(?:,\d{1,2})?)['’]([a-zçğıöşü]+)(?![\w'])")
    cases = Counter()
    for text in sorted(texts):
        for m in pattern.finditer(text):
            cases[(m.group(1), m.group(2))] += 1
    keys = sorted(cases)
    test = set(random.Random(SEED).sample(keys, len(keys) // 2))
    thousands = Counter()
    for text in sorted(texts):
        for m in THOUSANDS.finditer(text):
            thousands[(m.group(1), m.group(2))] += 1
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["id", "split", "written", "spoken", "count"])
    for n, (number, suffix) in enumerate(keys, 1):
        split = "test" if (number, suffix) in test else "dev"
        out.writerow([f"s{n:03d}", split, f"{number}'{suffix}", reading(number, suffix), cases[(number, suffix)]])
    for n, (number, suffix) in enumerate(sorted(thousands), 1):
        out.writerow([f"t{n:03d}", "thousands", f"{number}'{suffix}", reading(number, suffix), thousands[(number, suffix)]])


if __name__ == "__main__":
    main()
