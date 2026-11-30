"""Draw the held-out sample that data/ordinals/capitalised_test.tsv labels.

The rule for capitalised ordinals was written against capitalised_sample.tsv; this second sample is only for
reporting. It leaves out every case of the first one, takes every remaining Wikinews case (news is closer to what a
voice assistant reads, and years and small numbers end sentences there more often) and fills up to 300 from
Wikipedia with a fixed seed. The labels were added by hand afterwards.

  python build/sample_capitalised_test.py > sample.tsv
"""

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261201
SIZE = 300

with open(ROOT / "data/ordinals/occurrences.tsv", encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))
with open(ROOT / "data/ordinals/capitalised_sample.tsv", encoding="utf-8") as fh:
    dev = {int(r["line"]) for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)}
capitalised = [(i, r) for i, r in enumerate(rows, 2) if r["next_word"][:1].isupper() and i not in dev]
news = [x for x in capitalised if x[1]["source"] == "wikinews"]
wiki = [x for x in capitalised if x[1]["source"] == "wikipedia"]
picked = sorted(news + random.Random(SEED).sample(wiki, SIZE - len(news)), key=lambda x: x[0])

# fields hold no tabs or newlines; quotes stay as they are, as in occurrences.tsv
print("\t".join(["id", "line", "source", "number", "next_word", "label", "note", "context"]))
for n, (line, r) in enumerate(picked, 1):
    print("\t".join([f"t{n:03d}", str(line), r["source"], r["number"], r["next_word"], "", "", r["context"]]))
