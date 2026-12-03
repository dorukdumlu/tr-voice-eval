"""Scoring for text normalization: what nemo_tn.py and tn_command.py share.

A system gets the written text and must return what a speech synthesizer should read. It passes an item when its
output equals one of the accepted spoken forms after lower-casing (with Turkish dotted and dotless i) and dropping
punctuation, so "Saat on yedi otuz." and "saat on yedi otuz" match.

The money and date/time suites were made for a speech front end that reads the whole sentence: only the amounts or
the dates and times are written out in their references, and the other numbers stay as digits. A normalizer
writes those out too, so there it is scored on the spans alone: the accepted reading of each span must appear in
its output, in order, as whole words.
"""

import csv
import re
from collections.abc import Callable

from common import ROOT, data_hash

# name: (path, keep a row?)
SUITES = {
    "numbers": ("data/numbers/sentences.tsv", lambda r: r["status"] == "scored"),
    "assistant": ("data/assistant/formats.tsv", None),
    "banking": ("data/banking/formats.tsv", None),
    "money": ("data/money/sentences.tsv", None),
    "datetime": ("data/datetime/sentences.tsv", None),
}


def plain(text: str) -> str:
    """Lower-case with Turkish dotted and dotless i, punctuation dropped, whitespace collapsed."""
    text = text.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


# suites scored on their spans, and the column that lists them
SPANS = {"money": "amounts", "datetime": "spans"}


def span_readings(row: dict, column: str) -> list[set[str]]:
    """For each span of a row, its accepted readings, taken from the spoken forms."""
    spans = row[column].split(" | ")
    pieces, rest = [], row["written"]
    for s in spans:
        before, _, rest = rest.partition(s)
        pieces.append(before)
    pieces.append(rest)
    pattern = re.compile("(.+?)".join(re.escape(x) for x in pieces), re.S)
    readings = [set() for _ in spans]
    for spoken in row["spoken"].split("|"):
        for i, said in enumerate(pattern.fullmatch(spoken).groups()):
            readings[i].add(plain(said))
    return readings


def spans_read(readings: list[set[str]], got: str, spaces: bool = True) -> bool:
    """Does each span's reading appear in the output, in order, as whole words (or anywhere, with spaces ignored)?"""
    text, pos, edge = " " + plain(got) + " ", 0, " "
    if not spaces:
        text, edge = text.replace(" ", ""), ""
        readings = [{r.replace(" ", "") for r in accepted} for accepted in readings]
    for accepted in readings:
        found = [text.find(edge + r + edge, pos) for r in accepted]
        found = [(i, r) for i, r in zip(found, accepted) if i >= 0]
        if not found:
            return False
        i, r = min(found)
        pos = i + len(r) + 1
    return True


def load(name: str) -> list[dict]:
    path, keep = SUITES[name]
    # the numbers suite is quoted CSV; the others hold sentences that start with a quote and are not
    quoting = csv.QUOTE_MINIMAL if name == "numbers" else csv.QUOTE_NONE
    with open(ROOT / path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t", quoting=quoting))
    return [r for r in rows if keep is None or keep(r)]


def score(name: str, normalize: Callable[[list[str]], list[str]]) -> dict:
    """Run `normalize` on every written text of a suite, in one call, and score its outputs."""
    rows = load(name)
    outputs = normalize([r["written"] for r in rows])
    if len(outputs) != len(rows):
        raise ValueError(f"{name}: {len(rows)} texts in, {len(outputs)} out")
    failures = []
    joined = 0
    for r, got in zip(rows, outputs):
        accepted = {plain(s) for s in r["spoken"].split("|")}
        if name in SPANS:
            ok = spans_read(span_readings(r, SPANS[name]), got)
        else:
            ok = plain(got) in accepted
        if not ok:
            failures.append({"id": r["id"], "written": r["written"], "spoken": r["spoken"], "got": got})
            if name in SPANS:
                joined += spans_read(span_readings(r, SPANS[name]), got, spaces=False)
            else:
                joined += plain(got).replace(" ", "") in {s.replace(" ", "") for s in accepted}
    return {
        "data": data_hash(SUITES[name][0]),
        "total": len(rows),
        "passed": len(rows) - len(failures),
        # failures that would pass with spaces ignored: "onyedi" for "on yedi", the same when spoken
        "failures_only_in_spaces": joined,
        "failures": failures,
    }
