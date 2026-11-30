"""How Turkish asks the time, from OPUS-100 en-tr (mostly subtitles).

Picks pairs whose English side asks for the time, then counts the Turkish forms around "saat ... kaç".
  python time_phrases.py train.parquet
"""
import collections
import re
import sys

import pyarrow.parquet as pq

table = pq.read_table(sys.argv[1])
pairs = table.column("translation").to_pylist()
print("pairs:", len(pairs))

ASK_EN = re.compile(r"\bwhat time is it\b|\bwhat's the time\b|\bwhat time it is\b|\bdo you have the time\b|"
                    r"\btell me the time\b|\bwhat time do you have\b|\bwhat is the time\b", re.I)


def words(s):
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\wçğıöşü ]+", " ", s).split())


asks = [(words(p["tr"]), p["en"]) for p in pairs if ASK_EN.search(p["en"])]
print("English asks for the time:", len(asks))

# Turkish side contains a clock question
clock = [t for t, _ in asks if re.search(r"\bsaat\b|\bsaati\b|\bsaatin\b", t)]
print("of those, Turkish mentions saat:", len(clock))

# the clause holding the question: from up to two words before "saat" to the end of the clause
forms = collections.Counter()
for t in clock:
    m = re.search(r"((?:\S+ ){0,2})(saat\w*)((?: \S+){0,4})", t)
    if m:
        clause = (m.group(1) + m.group(2) + m.group(3)).strip()
        forms[clause] += 1
print("\nmost frequent clauses:")
for f, c in forms.most_common(50):
    print(f"{c:4d}  {f}")

# single words that come with the question
feat = collections.Counter()
for t in clock:
    for w in ["şu an", "şu anda", "şimdi", "acaba", "oldu", "olmuş", "tam", "biliyor musun", "söyler misin",
              "söyle", "lütfen", "kaçtır", "kaç oluyor", "ne kadar", "kaç gibi"]:
        if re.search(rf"\b{w}\b", t):
            feat[w] += 1
print("\nwords seen with the question (sentences containing them):")
for w, c in feat.most_common():
    print(f"{c:4d}  {w}")
