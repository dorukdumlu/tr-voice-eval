"""Collect every "<number>. <word>" from Turkish Wikipedia (2023-11-01 dump) and Wikinews.

  python build/ordinals_from_wiki.py OUT_DIR
Writes occurrences.tsv without a header: source, title, number, next word (as written), up to 80 characters of
context on each side. data/ordinals/occurrences.tsv is that file with a header added.
"""
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "tn-eval-script/0.1"}
SEED = 20261130
PATTERN = re.compile(r"(?<![\d.,])(\d{1,4})\. (\S+)")
SENT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÇĞİÖŞÜ\"“'(])")


def get_json(url, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print("retry", e, file=sys.stderr)
            time.sleep(20 * (i + 1))


def sentences(text):
    for para in text.split("\n"):
        para = re.sub(r"\s*\[\d+\]", "", para).strip()
        if para and not para.startswith(("==", "|", "{", "*", "#", "!")):
            # the splitter itself would cut at "3. Taksit"; keep whole paragraphs short enough instead
            for s in SENT.split(para):
                yield " ".join(s.split())


def occurrences(source, title, text):
    # match in whole paragraphs: splitting into sentences first would cut "1. Dünya Savaşı" at the dot
    for para in text.split("\n"):
        para = " ".join(re.sub(r"\s*\[\d+\]", "", para).split())
        if not para or para.startswith(("==", "|", "{", "*", "#", "!")):
            continue
        for m in PATTERN.finditer(para):
            context = para[max(0, m.start() - 80) : m.end() + 80]
            yield (source, title, m.group(1), m.group(2), context)


rows = []
rng = random.Random(SEED)
total = get_json("https://datasets-server.huggingface.co/size?dataset=wikimedia/wikipedia&config=20231101.tr")[
    "size"]["config"]["num_rows"]
for off in rng.sample(range(total - 100), 120):
    url = ("https://datasets-server.huggingface.co/rows?dataset=wikimedia/wikipedia&config=20231101.tr"
           f"&split=train&offset={off}&length=100")
    for r in get_json(url).get("rows", []):
        rows += occurrences("wikipedia", r["row"]["title"], r["row"]["text"])
    time.sleep(2)
print("wikipedia occurrences", len(rows), file=sys.stderr)

api = "https://tr.wikinews.org/w/api.php"
titles, cont = [], {}
while True:
    q = {"action": "query", "list": "allpages", "apnamespace": 0, "apfilterredir": "nonredirects", "aplimit": 500,
         "format": "json", **cont}
    d = get_json(api + "?" + urllib.parse.urlencode(q))
    titles += [p["title"] for p in d["query"]["allpages"]]
    if "continue" not in d:
        break
    cont = d["continue"]
for i in range(0, len(titles), 50):
    q = {"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
         "titles": "|".join(titles[i : i + 50]), "format": "json", "formatversion": 2}
    for p in get_json(api + "?" + urllib.parse.urlencode(q))["query"]["pages"]:
        if p.get("revisions"):
            t = p["revisions"][0]["slots"]["main"]["content"]
            t = re.sub(r"\{\{\s*(?:w|wp|v)\s*\|(?:[^{}|]*\|)?([^{}|]*)\}\}", r"\1", t)
            t = re.sub(r"\{\{[^{}]*\}\}", "", t)
            t = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", t)
            t = re.sub(r"\[\[([^\]]*)\]\]", r"\1", t)
            t = re.sub(r"<[^>]+>|'{2,}", "", t)
            rows += occurrences("wikinews", p["title"], t)
    time.sleep(2)

with open(OUT / "occurrences.tsv", "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write("\t".join(r) + "\n")
print("total occurrences", len(rows))
