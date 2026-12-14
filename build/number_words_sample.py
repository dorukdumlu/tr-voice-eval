"""Draw a fixed random sample of candidate tokens per bucket, with the sentence, for labelling."""
import json
import random
import sys

D, CAND, OUT = sys.argv[1:4]
rows = json.load(open(CAND, encoding="utf-8"))
TENS = ["yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def bucket(w, c):
    if w in TENS:
        return f"{w} bare" if not c else "tens suffixed"
    if w == "milyar":
        return "milyar"
    return f"{w} {'suffixed' if c else 'bare'}"


SIZE = {"on bare": 30, "on suffixed": 30, "yüz bare": 30, "yüz suffixed": 30, "bin bare": 30, "bin suffixed": 30,
        "tens suffixed": 40}
groups = {}
for r in rows:
    groups.setdefault(bucket(r[4], r[5]), []).append(r)
lines = {n: open(f"{D}/{n}", encoding="utf-8").read().split("\n") for n in ("wiki.tr.txt", "sentence-collector.txt", "setimes.txt")}
rng = random.Random(20261213)
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write("id\tbucket\tsource\tline\ttoken\tsentence\tlabel\tnote\n")
    k = 0
    for b in sorted(groups):
        pick = rng.sample(groups[b], min(SIZE.get(b, 20), len(groups[b])))
        for name, i, j, t, w, c in pick:
            k += 1
            f.write(f"s{k:03d}\t{b}\t{name}\t{i}\t{t}\t{lines[name][i].strip()}\t\t\n")
print(k, {b: len(g) for b, g in sorted(groups.items())})
