"""Draw the sample of data/suffixes/cases.tsv that a native speaker labels: is the reading right, and where is the stress.

The sample is stratified by what the suffix does to the stress. Every case whose stress does not follow the default
rule (the copula -DIr and -(y)DI, the clitic -(y)lA, -ki) is taken up to a cap, because those are where a reading can
be right and the stress wrong; the ordinary suffixes are drawn at random. Forms that the texts do not have but a
reader meets ("10'larca", "2'yle") are added by hand and marked "constructed".

The sheet shows only the written form and the reference reading, in a shuffled order, so the label is not led by a
category or by a system's output.

  python build/sample_suffix_check.py > data/suffixes/check_sample.tsv
"""

import csv
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261202

# (category, pattern on the suffix as written, how many to take)
STRATA = [
    ("ki", r".*ki", 8),
    ("copula -DIr", r"[dt][ıiuü]r", 8),
    ("copula -(y)DI", r"y?[dt][ıiuü]", 4),
    ("clitic -(y)lA", r"(y|s[ıiuü]y)?l[ae]", 4),
    ("ordinal", r".*nc[ıiuü]", 4),
    ("plural", r"l[ae]r.*", 6),
    ("-lI, -lIk", r"l[ıiuü]k?.*", 6),
    ("other", r".*", 16),
]
CONSTRUCTED = [
    ("10'larca", "onlarca"),
    ("100'lerce", "yüzlerce"),
    ("2'yle", "ikiyle"),
    ("3'üyle", "üçüyle"),
    ("1990'lardaki", "bin dokuz yüz doksanlardaki"),
    ("4'tü", "dörttü"),
]


def category(suffix: str) -> str:
    return next(name for name, pattern, _ in STRATA if re.fullmatch(pattern, suffix))


def main() -> None:
    with open(ROOT / "data/suffixes/cases.tsv", encoding="utf-8") as fh:
        cases = list(csv.DictReader(fh, delimiter="\t"))
    rng = random.Random(SEED)
    by_category = {name: [] for name, _, _ in STRATA}
    for c in cases:
        by_category[category(c["written"].split("'")[1])].append(c)
    picked = []
    for name, _, k in STRATA:
        group = by_category[name]
        picked += [(c["id"], name, c["written"], c["spoken"]) for c in rng.sample(group, min(k, len(group)))]
    picked += [("constructed", category(w.split("'")[1]), w, s) for w, s in CONSTRUCTED]
    rng.shuffle(picked)
    for name, _, _ in STRATA:
        print(f"{name}: {sum(p[1] == name for p in picked)} of {len(by_category[name])}", file=sys.stderr)
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["id", "case", "written", "spoken", "reading_ok", "stress", "note"])
    for n, (case, _, written, spoken) in enumerate(picked, 1):
        out.writerow([f"k{n:02d}", case, written, spoken, "", "", ""])


if __name__ == "__main__":
    main()
