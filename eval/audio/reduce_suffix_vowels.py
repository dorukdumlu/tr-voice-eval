"""Experiment: apply ph_turkish's vowel reductions to the suffix of the numberSuffixes output.

ph_turkish turns e/i/y/u/o into E/I/Y/U/O when the vowel ends the word or two non-vowels follow, and e into & before
r, n or l at the end; but not for words found in tr_list (isTranslationGiven), and a number keeps that flag with its
suffix. This rewrites only the suffix's vowels in the IPA, for the suffix sample, to hear whether it matters.
"""

import csv
import json
import os

W = os.environ.get("AUDIO_WORK", os.path.expanduser("~/audio-work"))
fx = json.load(open(f"{W}/ph_suffix-solo.json", encoding="utf-8"))
rows = list(
    csv.DictReader(
        open(os.path.join(os.path.dirname(__file__), "../../data/suffixes/check_sample.tsv"), encoding="utf-8"),
        delimiter="\t",
    )
)

VOWELS = set("aeiouyøœɯɪʊɛɔæ")
LAX = {"e": "ɛ", "i": "ɪ", "y": "ø", "u": "ʊ", "o": "ɔ"}
MARKS = set("ˈˌ")
LIQUID_NASAL = set("rɾnlɫ")
ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def last_number_word(n: int) -> str:
    if n == 0:
        return "sıfır"
    if n % 10:
        return ONES[n % 10]
    if n % 100:
        return TENS[(n % 100) // 10]
    if n % 1000:
        return "yüz"
    if n % 1_000_000:
        return "bin"
    return "milyon"


def lax(phonemes: list[str], suffix_segments: int) -> list[str]:
    """Reduce the vowels among the last `suffix_segments` segments of the last word."""
    ph = list(phonemes)
    end = len(ph)
    while end and ph[end - 1] in ".,:;?! ":
        end -= 1
    start = end
    count = 0
    while start > 0 and count < suffix_segments and ph[start - 1] != " ":
        start -= 1
        if ph[start] not in MARKS:
            count += 1
    segs = [i for i in range(start, end) if ph[i] not in MARKS]  # suffix segments, in order
    word_segs = segs  # what follows a suffix vowel inside the word is all in the suffix
    for n, i in enumerate(word_segs):
        v = ph[i]
        if v not in LAX:
            continue
        after = [ph[j] for j in word_segs[n + 1 :]]
        nxt = after[0] if after else None
        nxt2 = after[1] if len(after) > 1 else None
        later_vowel = any(a in VOWELS for a in after)
        if v == "e" and (nxt is None or nxt2 is None or nxt2 not in VOWELS) and nxt in LIQUID_NASAL:
            ph[i] = "æ"
            continue
        if not later_vowel or (nxt is not None and nxt not in VOWELS and (nxt2 is None or nxt2 not in VOWELS)):
            ph[i] = LAX[v]
    return ph


out = {}
for r in rows:
    k = f"suffixes/{r['id']}"
    number = int(r["written"].split("'")[0].replace(".", "").split(",")[0])
    spoken_last = r["spoken"].split()[-1]
    n_suffix = len(spoken_last) - len(last_number_word(number))
    sentences = fx[k]
    out[k] = sentences[:-1] + [lax(sentences[-1], n_suffix)]
json.dump(out, open(f"{W}/ph_lax.json", "w", encoding="utf-8"), ensure_ascii=False)
for r in rows:
    k = f"suffixes/{r['id']}"
    a, b = "".join(fx[k][-1]), "".join(out[k][-1])
    if a != b:
        print(f"{r['written']:<14} {a:<36} -> {b}")
print(sum("".join(fx[k][-1]) != "".join(out[k][-1]) for k in out), "of", len(out), "changed")
