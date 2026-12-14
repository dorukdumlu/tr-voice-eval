"""Did the grammar turn each sampled token into digits? Compare with the label."""
import csv
import sys
import re
from collections import Counter

rows = list(csv.DictReader(open("sample_labelled.tsv", encoding="utf-8"), delimiter="\t"))
inp = [l.rstrip("\n") for l in open("itn_in.txt", encoding="utf-8")]
out = [l.rstrip("\n").split(" -> ", 1)[1].split(" | ")[0] for l in open(sys.argv[1] if len(sys.argv) > 1 else "itn_out.txt", encoding="utf-8") if " -> " in l]
assert len(rows) == len(out) == len(inp)
res = Counter()
detail = []
for r, i, o in zip(rows, inp, out):
    t = r["token"].lower()
    words_i = re.findall(r"[\w'’]+", i)
    words_o = re.findall(r"[\w'’]+", o)
    converted = words_o.count(t) < words_i.count(t)
    res[(r["bucket"], r["label"], converted)] += 1
    if converted != (r["label"] == "N"):
        detail.append(f"{r['id']} {r['label']} {'converted' if converted else 'kept'} [{t}] {o[:150]}")
tab = Counter()
for (b, l, c), v in res.items():
    tab[(l, c)] += v
for l in "NIW":
    print(l, "converted", tab[(l, True)], "kept", tab[(l, False)])
print("\n".join(detail))
