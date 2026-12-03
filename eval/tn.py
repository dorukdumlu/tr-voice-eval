"""Scoring for text normalization: what nemo_tn.py and tn_command.py share.

A system gets the written text and must return what a speech synthesizer should read. It passes an item when its
output equals one of the accepted spoken forms after lower-casing (with Turkish dotted and dotless i) and dropping
punctuation, so "Saat on yedi otuz." and "saat on yedi otuz" match.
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
        if plain(got) not in accepted:
            failures.append({"id": r["id"], "written": r["written"], "spoken": r["spoken"], "got": got})
            joined += plain(got).replace(" ", "") in {s.replace(" ", "") for s in accepted}
    return {
        "data": data_hash(SUITES[name][0]),
        "total": len(rows),
        "passed": len(rows) - len(failures),
        # failures that would pass with spaces ignored: "onyedi" for "on yedi", the same when spoken
        "failures_only_in_spaces": joined,
        "failures": failures,
    }
