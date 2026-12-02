"""Score what a speech recogniser heard from a Piper voice against the accepted readings.

eval/audio/ makes the audio: the phonemes of one espeak-ng build (eval/audio/phonemize.py), a Piper voice
(eval/audio/synth.py), then Whisper (eval/audio/transcribe.py). This compares the transcript with every accepted form
of the item, the written one included, since Whisper may write "4'e" as digits. An item passes when the transcript
equals one of them after Turkish lower-casing and with punctuation removed; the character error rate to the closest
form is kept for each item.

Whisper corrects what it hears, so an item can pass with a wrong reading ("dört e" heard, "4'e" written). A pass
means the audio was understood, not that it was said right; the listening check in data/audio covers that.

  python eval/audio_score.py --hyp hyp_upstream.json --label espeak-upstream --system '{"commit": "..."}'
"""

import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

from common import ROOT, data_hash, write_run

SUITES = {
    "numbers": "data/numbers/sentences.tsv",
    "assistant": "data/assistant/formats.tsv",
    "suffixes": "data/suffixes/check_sample.tsv",
}


def normalise(text: str) -> str:
    """Turkish lower case, apostrophes dropped ("Türkiye'nin" is one word), other punctuation and symbols to spaces."""
    text = unicodedata.normalize("NFC", text).replace("İ", "i").replace("I", "ı").lower()
    text = re.sub(r"(?<=\w)['’‘`´](?=\w)", "", text)
    text = "".join(" " if unicodedata.category(c)[0] in "PS" else c for c in text)
    return " ".join(text.split())


def cer(ref: str, hyp: str) -> float:
    """Character error rate without spaces, so "on dokuz" and "ondokuz" are the same."""
    a, b = ref.replace(" ", ""), hyp.replace(" ", "")
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1] / max(1, len(a))


def accepted() -> dict:
    """{suite: [(id, [accepted forms, written first])]}"""
    out = {}
    with open(ROOT / SUITES["numbers"], encoding="utf-8") as fh:
        out["numbers"] = [
            (r["id"], [r["written"], *r["spoken"].split("|")])
            for r in csv.DictReader(fh, delimiter="\t")
            if r["status"] == "scored"
        ]
    with open(ROOT / SUITES["assistant"], encoding="utf-8") as fh:
        out["assistant"] = [
            (r["id"], [r["written"], *r["spoken"].split("|")]) for r in csv.DictReader(fh, delimiter="\t")
        ]
    with open(ROOT / SUITES["suffixes"], encoding="utf-8") as fh:
        out["suffixes"] = [
            (r["id"], [r["written"], r["spoken"] if r["reading_ok"] == "e" else r["note"]])
            for r in csv.DictReader(fh, delimiter="\t")
        ]
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--hyp", type=Path, required=True, help="output of eval/audio/transcribe.py")
    p.add_argument("--label", required=True)
    p.add_argument("--system", type=json.loads, required=True, help="JSON: the espeak-ng build, voice and recogniser")
    args = p.parse_args()
    hyp = json.loads(args.hyp.read_text(encoding="utf-8"))
    suites = {}
    for suite, items in accepted().items():
        failures, total_cer = [], 0.0
        for item_id, forms in items:
            got = hyp["hyp"][f"{suite}_{item_id}"]
            best = min(cer(normalise(f), normalise(got)) for f in forms)
            total_cer += best
            if best > 0:
                failures.append({"id": item_id, "written": forms[0], "got": got, "cer": round(best, 3)})
        suites[suite] = {
            "data": data_hash(SUITES[suite]),
            "total": len(items),
            "passed": len(items) - len(failures),
            "mean_cer": round(total_cer / len(items), 4),
            "failures": failures,
        }
        print(f"{args.label} {suite}: {suites[suite]['passed']}/{len(items)}, mean CER {suites[suite]['mean_cer']}")
    write_run("audio", args.label, {**args.system, "recogniser": hyp["model"]}, suites)


if __name__ == "__main__":
    main()
