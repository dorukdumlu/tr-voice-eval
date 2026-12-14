"""Count tokens that a Turkish ITN could read as a number word >= 10, in Common Voice tr sentences."""
import collections
import json
import re
import sys

from nemo_text_processing.inverse_text_normalization.tr.taggers.cardinal import suffix_chains
from nemo_text_processing.text_normalization.tr.inflection import SOFTENING, inflect_word, number_words

D = sys.argv[1]
BIG = ["on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan", "yüz", "bin", "milyon", "milyar"]
SMALL = [w for w in number_words() if w not in BIG]
form_of = {}
for w in number_words():
    form_of[w] = (w, "")
    for c in suffix_chains(w):
        f = inflect_word(w, c)
        form_of.setdefault(f, (w, c))


def lower(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


TOK = re.compile(r"[a-zçğıöşüâîû]+(?:['’][a-zçğıöşüâîû]+)?")
counts = collections.Counter()
by_form = collections.Counter()
rows = []
for name in ("wiki.tr.txt", "sentence-collector.txt", "setimes.txt"):
    for i, line in enumerate(open(f"{D}/{name}", encoding="utf-8")):
        toks = TOK.findall(lower(line))
        for j, t in enumerate(toks):
            if t in form_of:
                w, c = form_of[t]
                if w in BIG:
                    counts[(name, w, bool(c))] += 1
                    by_form[t] += 1
                    rows.append((name, i, j, t, w, c))
json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
print("total candidate tokens", len(rows))
for w in BIG:
    bare = sum(v for (n, ww, s), v in counts.items() if ww == w and not s)
    suf = sum(v for (n, ww, s), v in counts.items() if ww == w and s)
    print(f"{w:8} bare {bare:6} suffixed {suf:6}")
print(by_form.most_common(40))
