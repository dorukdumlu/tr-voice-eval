"""Draw sentences with a written date ("15.01.2027", "01/06/2027") or time ("17:00", "saat 14.30'da") from text
nobody wrote for this repository.

The banking suite (data/banking) is what a change to the reading of dates and times is written against; this sample
is held out from that work and scored once on the finished change.

Sources (open licences), searched with CirrusSearch:
  - Turkish Wikinews (tr.wikinews.org), CC BY 2.5
  - Turkish Wikipedia (tr.wikipedia.org), CC BY-SA 4.0

At most one sentence per article and kind; a sentence must be 30-250 characters long and not a reference line
("((Türkçe)) ... Anadolu Ajansı, 03.04.2020"). PER_KIND dates and PER_KIND times are taken, half from each source
where it has enough. Search results change as the wikis do; data/datetime/sentences.tsv is the
reference copy.

  python build/datetime_from_wiki.py > datetime_raw.tsv
"""

import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request

SEED = 20261204
REFERENCE = re.compile(r"^\(\(|https?:|www\.|\w\.(com|net|org)\b")
PER_KIND = 60
UA = {"User-Agent": "tn-eval-script/0.1"}
SOURCES = {"wikinews": "https://tr.wikinews.org/w/api.php", "wikipedia": "https://tr.wikipedia.org/w/api.php"}
QUERIES = {
    "date": [r"insource:/[0-9]\.[01][0-9]\.(19|20)[0-9][0-9]/", r"insource:/[0-9]\/[01]?[0-9]\/(19|20)[0-9][0-9]/"],
    "time": [r"insource:/[0-9]:[0-5][0-9]/", r"insource:/saat [0-9]+\.[0-5][0-9]/"],
}
DATE = re.compile(r"(?<![\d.,/])(?:0?[1-9]|[12]\d|3[01])([./])(?:0?[1-9]|1[0-2])\1(?:1[89]\d\d|20\d\d)(?![\d./])")
TIME = re.compile(
    r"(?<![\d.,:])(?:[01]?\d|2[0-3]):[0-5]\d(?![\d:.,])"  # 17:00
    r"|(?<=[Ss]aat )(?:[01]?\d|2[0-3])\.[0-5]\d(?![\d.,])"  # saat 14.30
    r"|(?<![\d.,])(?:[01]?\d|2[0-3])\.[0-5]\d(?=['’][a-zçğıöşü])"  # 14.30'da
)
KINDS = {"date": DATE, "time": TIME}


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
    while offset is not None and offset < 1000:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srnamespace": 0,
            "srlimit": 500,
            "srwhat": "text",
            "sroffset": offset,
            "format": "json",
        }
        d = get_json(api + "?" + urllib.parse.urlencode(params))
        titles += [h["title"] for h in d.get("query", {}).get("search", [])]
        offset = d.get("continue", {}).get("sroffset")
        time.sleep(0.5)
    return titles


def plain_text(api, title):
    params = {
        "action": "query",
        "prop": "extracts",
        "explaintext": 1,
        "titles": title,
        "format": "json",
        "redirects": 1,
    }
    pages = get_json(api + "?" + urllib.parse.urlencode(params))["query"]["pages"]
    return next(iter(pages.values())).get("extract", "")


def sentences(text):
    for para in text.split("\n"):
        if para.startswith("=") or not para.strip():
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ\"“])", para.strip()):
            yield " ".join(s.split())


def main():
    rng = random.Random(SEED)
    out = ["\t".join(["id", "kind", "source", "title", "written"])]
    n = 0
    for kind, pattern in KINDS.items():
        taken = 0
        for k, (source, api) in enumerate(SOURCES.items()):
            quota = PER_KIND // 2 if k == 0 else PER_KIND
            titles = sorted({t for q in QUERIES[kind] for t in search(api, q)})
            print(f"{kind} {source}: {len(titles)} articles", file=sys.stderr)
            rng.shuffle(titles)
            for title in titles:
                if taken >= quota:
                    break
                cands = [
                    s
                    for s in sentences(plain_text(api, title))
                    if 30 <= len(s) <= 250 and pattern.search(s) and not REFERENCE.search(s)
                ]
                time.sleep(1.5)
                if not cands:
                    continue
                n += 1
                taken += 1
                out.append("\t".join([f"d{n:03d}", kind, source, title, rng.choice(cands)]))
    print("\n".join(out))


if __name__ == "__main__":
    main()
