"""Build data/datetime/sentences.tsv from the sentences build/datetime_from_wiki.py drew: find the dates and times,
read them.

Each date or time is read by the Turkish NeMo grammar (NVIDIA/NeMo-text-processing#547); the readings below were
checked by hand and override it where it was wrong. `spoken` is the sentence with each date or time replaced by its
reading, so only those differ from `written`. Run with a Python that has that grammar and pynini:

  PYTHONPATH=/path/to/NeMo-text-processing python build/datetime_readings.py datetime_raw.tsv > data/datetime/sentences.tsv
"""

import csv
import itertools
import re
import sys

from nemo_text_processing.text_normalization.normalize import Normalizer

# a suffix, which may be followed by punctuation ("10.04'te,"); without one, the number must end there
SUFFIX = r"['’][a-zçğıöşü]+(?!\w)"
DATE = (
    rf"(?<![\d.,/])(?:0?[1-9]|[12]\d|3[01])([./])(?:0?[1-9]|1[0-2])\1(?:1[89]\d\d|20\d\d)(?:{SUFFIX}|(?![\d./\w'’]))"
)
TIME = (
    rf"(?<![\d.,:])(?:[01]?\d|2[0-3]):[0-5]\d(?:{SUFFIX}|(?![\d:.,\w'’]))"
    rf"|(?<=[Ss]aat )(?:[01]?\d|2[0-3])\.[0-5]\d(?:{SUFFIX}|(?![\d.,\w'’]))"
    rf"|(?<![\d.,])(?:[01]?\d|2[0-3])\.[0-5]\d{SUFFIX}"
)
SPAN = re.compile(rf"{DATE}|{TIME}")

DROP = {
    # reference lines: a source and its date, not text to read out
    **{i: "a reference line" for i in "d001 d002 d003 d004 d006 d007 d008 d010 d011 d024".split()},
    **{i: "an access date in a reference" for i in "d023 d031 d034 d046 d055 d059 d060".split()},
    # "n:nn" that is not a time of day
    "d070": "English text (5:57 a.m.)",
    "d096": "the length of a song",
    "d097": "the length of a song",
    "d101": "a reference to a passage (De Officiis 1:22)",
    "d111": "a Bible verse (Matta 21:42)",
}
# where NeMo's reading is wrong or one of several; readings separated by " / "
READINGS = {
    ("d085", "21.50"): "yirmi bir elli",
    ("d073", "00.01'den"): "sıfır sıfır birden / sıfır birden",
    # found only when espeak-ng was scored on the suite: the two sentences it failed had these references
    ("d115", "22.05"): "yirmi iki sıfır beş",
    ("d117", "20.10"): "yirmi on",
    # the same sentence has "10/24/1980", so the date is written month first: 6 May
    ("d051", "05/06/1979"): "altı mayıs bin dokuz yüz yetmiş dokuz",
}


def main() -> None:
    normalizer = Normalizer(input_case="cased", lang="tr", cache_dir=None)
    with open(sys.argv[1], encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))  # sentences start with quotes
    print("\t".join(["id", "kind", "source", "title", "written", "spans", "spoken"]))
    for r in rows:
        if r["id"] in DROP:
            continue
        written = r["written"]
        found = [(m.start(), m.group(0)) for m in SPAN.finditer(written)]
        if not found:
            continue
        options = []
        for _, span in found:
            said = READINGS.get((r["id"], span)) or normalizer.normalize(span, punct_post_process=True)
            options.append(said.split(" / "))
        spoken = []
        for combo in itertools.product(*options):
            text, pos = "", 0
            for (start, span), said in zip(found, combo):
                text += written[pos:start] + said
                pos = start + len(span)
            spoken.append(text + written[pos:])
        spans = " | ".join(span for _, span in found)
        print("\t".join([r["id"], r["kind"], r["source"], r["title"], written, spans, "|".join(spoken)]))


if __name__ == "__main__":
    main()
