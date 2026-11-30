"""How Turkish asks the date or the day of the week, from OPUS-100 en-tr (mostly subtitles).

  python -P date_phrases.py train.parquet
"""
import collections
import re
import sys

import pyarrow.parquet as pq

pairs = pq.read_table(sys.argv[1]).column("translation").to_pylist()

DATE_EN = re.compile(r"\bwhat(?:'s| is) (?:the|today's) date\b|\bwhat date is (?:it|today)\b|\bwhat's the date today\b|"
                     r"\bwhat day is (?:it|today)\b|\bwhat day of the week\b|\bwhat's today\b", re.I)


def words(s):
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\wçğıöşü ]+", " ", s).split())


asks = [(words(p["tr"]), p["en"]) for p in pairs if DATE_EN.search(p["en"])]
print("English asks for the date or day:", len(asks))
date_asks = [t for t, e in asks if re.search(r"date", e, re.I)]
day_asks = [t for t, e in asks if re.search(r"\bday\b", e, re.I)]
print(f"  date: {len(date_asks)}, day: {len(day_asks)}")


def clauses(items):
    c = collections.Counter()
    for t in items:
        m = re.search(r"((?:\S+ ){0,2})(bugün\S*|tarih\S*|ayın\S*|günlerden\S*|gün\S*|kaçı\S*)((?: \S+){0,3})", t)
        c[(m.group(0) if m else t).strip()] += 1
    return c


for title, items in [("date questions", date_asks), ("day questions", day_asks)]:
    print(f"\n== {title}")
    for f, n in clauses(items).most_common(30):
        print(f"{n:4d}  {f}")
