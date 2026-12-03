"""Draw sentences with an amount of money from text nobody wrote for this repository.

The banking suite (data/banking) was written here and is what a change to the reading of amounts is measured on
first; this sample is held out from that work. A rule is written against the banking suite and then scored once
on this sample.

Sources (open licences), searched with CirrusSearch for a digit before "TL", "lira" or "kuruş", or "₺":
  - Turkish Wikinews (tr.wikinews.org), CC BY 2.5
  - Turkish Wikipedia (tr.wikipedia.org), CC BY-SA 4.0

At most one sentence per article; a sentence must be 30-250 characters long. Articles are drawn with a fixed
seed, but search results change as the wikis do, so a rerun can differ; data/money/sentences.tsv is the reference
copy.

  python build/money_from_wiki.py > sentences_raw.tsv
"""

import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request

SEED = 20261203
PER_SOURCE = 75
UA = {"User-Agent": "tn-eval-script/0.1"}
SOURCES = {"wikinews": "https://tr.wikinews.org/w/api.php", "wikipedia": "https://tr.wikipedia.org/w/api.php"}
QUERIES = [r"insource:/[0-9] ?(TL|lira|kuruş)/", r"insource:/₺ ?[0-9]/"]
NUM = r"[0-9]{1,3}(?:\.[0-9]{3})*(?:,[0-9]{1,2})?|[0-9]+(?:,[0-9]{1,2})?"
MONEY = re.compile(
    rf"(?<![\w.,])(?:₺ ?(?:{NUM})|(?:{NUM})(?: (?:bin|milyon|milyar|trilyon))? ?(?:TL|₺|lira|Türk lirası|kuruş))(?![\w])"
)


def get_json(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            time.sleep(60 if getattr(e, "code", None) == 429 else 2 * (i + 1))


def search(api, query):
    titles, offset = [], 0
    while offset is not None and offset < 2000:
        params = {"action": "query", "list": "search", "srsearch": query, "srnamespace": 0, "srlimit": 500,
                  "srwhat": "text", "sroffset": offset, "format": "json"}
        d = get_json(api + "?" + urllib.parse.urlencode(params))
        titles += [h["title"] for h in d["query"]["search"]]
        offset = d.get("continue", {}).get("sroffset")
        time.sleep(0.5)
    return titles


def plain_text(api, title):
    params = {"action": "query", "prop": "extracts", "explaintext": 1, "titles": title, "format": "json",
              "redirects": 1}
    pages = get_json(api + "?" + urllib.parse.urlencode(params))["query"]["pages"]
    return next(iter(pages.values())).get("extract", "")


def sentences(text):
    for para in text.split("\n"):
        if para.startswith("=") or not para.strip():
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9\"“])", para.strip()):
            yield s.strip()


def main():
    rng = random.Random(SEED)
    out = ["\t".join(["id", "source", "title", "written"])]
    n = 0
    for source, api in SOURCES.items():
        titles = sorted({t for q in QUERIES for t in search(api, q)})
        print(f"{source}: {len(titles)} articles", file=sys.stderr)
        rng.shuffle(titles)
        taken = 0
        for title in titles:
            if taken == PER_SOURCE:
                break
            cands = [s for s in sentences(plain_text(api, title)) if 30 <= len(s) <= 250 and MONEY.search(s)]
            time.sleep(1.5)
            if not cands:
                continue
            s = rng.choice(cands)
            n += 1
            taken += 1
            out.append("\t".join([f"m{n:03d}", source, title, " ".join(s.split())]))
    print("\n".join(out))


if __name__ == "__main__":
    main()
