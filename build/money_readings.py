"""Build data/money/sentences.tsv from the sentences build/money_from_wiki.py drew: find the amounts, read them.

Each amount is read by the Turkish NeMo grammar (NVIDIA/NeMo-text-processing#547); the readings below were checked
by hand and override it where it was wrong. `spoken` is the sentence with each amount replaced by its reading, so
only the amounts differ from `written`. Run with a Python that has that grammar and pynini:

  PYTHONPATH=/path/to/NeMo-text-processing python build/money_readings.py sentences_raw.tsv > data/money/sentences.tsv
"""

import csv
import itertools
import re
import sys

from nemo_text_processing.text_normalization.normalize import Normalizer

NUM = r"[0-9]{1,3}(?:\.[0-9]{3})+(?:,[0-9]{1,2})?|[0-9]+(?:,[0-9]{1,2})?"
NUMW = rf"(?:{NUM})(?: (?:bin|milyon|milyar|trilyon)(?: (?:{NUM})(?= ))?)*"
CUR = r"Türk lirası|Osmanlı lirası|YTL|TL|₺|lira|kuruş|\$"
AMOUNT = re.compile(rf"(?<![\w.,])(?:₺ ?{NUMW}(?: (?:lira|kuruş))?|{NUMW} ?(?:{CUR}))(?:['’][a-zçğıöşü]+)?(?![\w])")

DROP = {
    "m005": "a citation line",
    "m012": "a heading",
    "m019": 'a suffix written as its own word, "110TL den"',
    "m043": 'garbled in the source, "₺3 milyon 963 lira"',
    "m056": "cut off",
    "m060": "cut off",
    "m063": 'an Ottoman coin name, "6\'lık"',
    "m072": "YTL, no longer said",
    "m078": 'an asteroid designation, "1924 TL"',
}
# Amounts with a suffix and no apostrophe, which the pattern misses.
MISSED = {
    "m004": [("42 kuruşa", "kırk iki kuruşa")],
    "m017": [("2.500 liraya", "iki bin beş yüz liraya")],
    "m025": [("33 liraya", "otuz üç liraya")],
}
# Where NeMo's reading is wrong (₺ with milyon or milyar) or one of several; readings separated by " / ".
READINGS = {
    ("m020", "₺10,7 milyon"): "on virgül yedi milyon lira",
    ("m021", "₺5 milyar"): "beş milyar lira",
    ("m021", "₺500 milyon"): "beş yüz milyon lira",
    ("m045", "₺48,6 milyon"): "kırk sekiz virgül altı milyon lira",
    ("m047", "₺1,65 milyon"): "bir virgül altmış beş milyon lira",
    ("m061", "115,1 milyar ₺"): "yüz on beş virgül bir milyar lira",
    ("m040", "45 milyon 157 bin 918,24 lira"): "kırk beş milyon yüz elli yedi bin dokuz yüz on sekiz lira yirmi dört "
    "kuruş / kırk beş milyon yüz elli yedi bin dokuz yüz on sekiz virgül yirmi dört lira",
    ("m081", "18.229,5 kuruş"): "on sekiz bin iki yüz yirmi dokuz buçuk kuruş / on sekiz bin iki yüz yirmi dokuz virgül "
    "beş kuruş",
}
# TL and ₺ may also be read "Türk lirası", but not with kuruş after it ("bir lira kırk beş kuruş").
FORMAL = {
    "": "lirası",
    "ya": "lirasına",
    "dan": "lirasından",
    "lık": "liralık",
    "dır": "lirasıdır",
    "nın": "lirasının",
    "da": "lirasında",
}


def readings(normalizer, row_id: str, amount: str) -> list[str]:
    said = READINGS.get((row_id, amount)) or normalizer.normalize(amount, punct_post_process=True)
    options = said.split(" / ")
    if re.search(r"(?<!Y)TL|₺", amount):
        full = [re.sub(r"\blira(\w*)", lambda m: "Türk " + FORMAL[m.group(1)], o) for o in options if "kuruş" not in o]
        options = list(dict.fromkeys(options + full))
    return options


def main() -> None:
    normalizer = Normalizer(input_case="cased", lang="tr", cache_dir=None)
    with open(sys.argv[1], encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    print("\t".join(["id", "source", "title", "written", "amounts", "spoken"]))
    for r in rows:
        if r["id"] in DROP:
            continue
        written = r["written"]
        found = [(m.start(), m.group(0), None) for m in AMOUNT.finditer(written)]
        found += [(written.index(a), a, said) for a, said in MISSED.get(r["id"], [])]
        found.sort(key=lambda f: f[0])
        options = [[said] if said else readings(normalizer, r["id"], a) for _, a, said in found]
        spoken = []
        for combo in itertools.product(*options):
            text, pos = "", 0
            for (start, amount, _), said in zip(found, combo):
                text += written[pos:start] + said
                pos = start + len(amount)
            spoken.append(text + written[pos:])
        amounts = " | ".join(a for _, a, _ in found)
        print("\t".join([r["id"], r["source"], r["title"], written, amounts, "|".join(spoken)]))


if __name__ == "__main__":
    main()
