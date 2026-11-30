"""Draw the random sample of capitalised cases that data/ordinals/capitalised_sample.tsv labels.

Writes the sample with an empty `label` column; the labels were added by hand afterwards (see data/ordinals/README.md).

  python build/sample_capitalised.py > sample.tsv
"""

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261130
SIZE = 300

with open(ROOT / "data/ordinals/occurrences.tsv", encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
capitalised = [(i, r) for i, r in enumerate(rows, 2) if r["next_word"][:1].isupper()]
picked = sorted(random.Random(SEED).sample(capitalised, SIZE), key=lambda x: x[0])

# fields hold no tabs or newlines; quotes stay as they are, as in occurrences.tsv
print("\t".join(["id", "line", "number", "next_word", "context", "label", "note"]))
for n, (line, r) in enumerate(picked, 1):
    print("\t".join([f"c{n:03d}", str(line), r["number"], r["next_word"], r["context"], "", ""]))
