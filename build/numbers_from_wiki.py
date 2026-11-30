"""Build the number suite: Turkish sentences with digits from text nobody wrote for it.

Sources (open licences):
  - Turkish Wikipedia, 2023-11-01 dump (wikimedia/wikipedia, 20231101.tr), CC BY-SA 3.0, blocks of rows read
    through the Hugging Face datasets-server API at offsets drawn from a fixed seed.
  - Turkish Wikinews (tr.wikinews.org), CC BY 2.5, all main-namespace articles listed, a seeded sample read.

At most one sentence per article; a sentence must contain a digit and be 30-250 characters long.

The published set also skipped sentences that were in an earlier, unpublished set (dev.tsv/test.tsv next to this
script, if present), and Wikinews changes over time, so a rerun can differ a little. data/numbers/sentences.tsv
is the reference copy.

  python build/numbers_from_wiki.py OUT_DIR
"""
import hashlib
import json
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

SEED = 20261129
N_PER_SOURCE = 100
UA = {"User-Agent": "tn-eval-script/0.1"}
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).parent


def get_json(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print("retry", url[:80], e, file=sys.stderr)
            time.sleep(15 * (i + 1))


SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÇĞİÖŞÜ0-9\"“'(])")


def candidate_sentences(text):
    out = []
    for para in text.split("\n"):
        para = re.sub(r"\s*\[\d+\]", "", para).strip()  # footnote markers: "kullanımı olabilir.[5] [6]"
        if not para or para.startswith(("==", "|", "{", "*", "#", "!")):
            continue
        for s in SENT_SPLIT.split(para):
            s = " ".join(s.split())
            if not (30 <= len(s) <= 250) or not re.search(r"\d", s):
                continue
            if s.count("|") or s.count("=") > 1 or "http" in s:
                continue
            out.append(s)
    return out


def existing_sentences():
    seen = set()
    for name in ("dev.tsv", "test.tsv"):
        p = HERE / name
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                seen.add(line.split("\t")[-1].strip())
    return seen


def wikipedia(rng, seen):
    total = get_json(
        "https://datasets-server.huggingface.co/size?dataset=wikimedia/wikipedia&config=20231101.tr"
    )["size"]["config"]["num_rows"]
    # blocks of 100 consecutive rows at seeded offsets, at most 7 articles from a block
    offsets = rng.sample(range(total - 100), 40)
    picked = []
    for off in offsets:
        if len(picked) >= N_PER_SOURCE:
            break
        url = (
            "https://datasets-server.huggingface.co/rows?dataset=wikimedia/wikipedia&config=20231101.tr"
            f"&split=train&offset={off}&length=100"
        )
        rows = [r["row"] for r in get_json(url).get("rows", [])]
        rng.shuffle(rows)
        taken = 0
        for row in rows:
            if taken >= 7 or len(picked) >= N_PER_SOURCE:
                break
            cands = [s for s in candidate_sentences(row["text"]) if s not in seen]
            if cands:
                picked.append(("wikipedia", row["title"], rng.choice(cands)))
                taken += 1
        time.sleep(2)
    return picked


def wikinews(rng, seen):
    api = "https://tr.wikinews.org/w/api.php"
    titles, cont = [], {}
    while True:
        q = {"action": "query", "list": "allpages", "apnamespace": 0, "apfilterredir": "nonredirects",
             "aplimit": 500, "format": "json", **cont}
        d = get_json(api + "?" + urllib.parse.urlencode(q))
        titles += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            break
        cont = d["continue"]
    titles.sort()
    order = rng.sample(titles, len(titles))
    picked = []
    # TextExtracts gives the full text of one page per request, so the wikitext of 50 pages is read and cleaned
    for i in range(0, len(order), 50):
        if len(picked) >= N_PER_SOURCE:
            break
        batch = order[i : i + 50]
        q = {"action": "query", "prop": "revisions", "rvprop": "content|ids", "rvslots": "main",
             "titles": "|".join(batch), "format": "json", "formatversion": 2}
        pages = get_json(api + "?" + urllib.parse.urlencode(q))["query"]["pages"]
        by_title = {}
        for p in pages:
            if p.get("revisions"):
                rev = p["revisions"][0]
                by_title[p["title"]] = (rev["revid"], clean_wikitext(rev["slots"]["main"]["content"]))
        for t in batch:  # keep the seeded order
            if len(picked) >= N_PER_SOURCE:
                break
            revid, text = by_title.get(t, (0, ""))
            cands = [s for s in candidate_sentences(text) if s not in seen]
            if cands:
                picked.append(("wikinews", f"{t} (rev {revid})", rng.choice(cands)))
        time.sleep(2)
    return picked, len(titles)


def clean_wikitext(text):
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    # link templates keep their text: {{w|Mısır}}'de, {{w|Ankara|Ankara'da}}
    text = re.sub(r"\{\{\s*(?:w|wp|v|vikipedi)\s*\|([^{}|]*)\}\}", r"\1", text, flags=re.I)
    text = re.sub(r"\{\{\s*(?:w|wp|v|vikipedi)\s*\|[^{}|]*\|([^{}|]*)\}\}", r"\1", text, flags=re.I)
    text = re.sub(r"^\s*\[?\[?[a-z]{2,3}(?:-[a-z]+)?:.*$", "", text, flags=re.M)  # interlanguage links
    for _ in range(3):  # nested templates
        text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\{\|.*?\|\}", "", text, flags=re.S)  # tables
    text = re.sub(r"\[\[(?:Dosya|Resim|File|Image|Kategori|Category):[^\]]*\]\]", "", text, flags=re.I)
    text = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[\[([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\]", "", text)
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("&nbsp;", " ")
    return text


def main():
    rng = random.Random(SEED)
    seen = existing_sentences()
    wp = wikipedia(rng, seen)
    wn, n_titles = wikinews(rng, seen)
    rows = wp + wn
    lines = [f"{i + 1:03d}\t{src}\t{title}\t{s}" for i, (src, title, s) in enumerate(rows)]
    body = "\n".join(lines) + "\n"
    (OUT / "independent.tsv").write_text(body, encoding="utf-8")
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    (OUT / "independent.sha256").write_text(digest + "  independent.tsv\n", encoding="utf-8")
    (OUT / "independent_sentences.txt").write_text("\n".join(s for _, _, s in rows) + "\n", encoding="utf-8")
    print(f"wikipedia {len(wp)}, wikinews {len(wn)} (of {n_titles} articles), sha256 {digest}")


if __name__ == "__main__":
    main()
