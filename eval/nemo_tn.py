"""Score NeMo text normalization (lang=tr) on the assistant and banking suites.

The number suite's references are NeMo's own output, checked by hand, so NeMo is not scored against them; its
result on that set comes from the labelling (data/numbers/README.md). Text is compared after lower-casing and
dropping punctuation, so "Saat on yedi otuz." and "saat on yedi otuz" match.

  python eval/nemo_tn.py --nemo /path/to/NeMo-text-processing --label nemo-pr547
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from common import ROOT, data_hash, git_commit, write_run

SUITES = {"assistant": "data/assistant/formats.tsv", "banking": "data/banking/formats.tsv"}


def plain(text: str) -> str:
    """Lower-case with Turkish dotted and dotless i, punctuation dropped, whitespace collapsed."""
    text = text.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\w]+", " ", text).split())


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--nemo", type=Path, required=True, help="NeMo-text-processing checkout with the tr grammar")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()
    sys.path.insert(0, str(args.nemo))
    from nemo_text_processing.text_normalization.normalize import Normalizer

    normalizer = Normalizer(input_case="cased", lang="tr", cache_dir=None)
    suites = {}
    for name, path in SUITES.items():
        with open(ROOT / path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh, delimiter="\t"))
        failures = []
        for r in rows:
            got = normalizer.normalize(r["written"], punct_post_process=True)
            if plain(got) not in {plain(s) for s in r["spoken"].split("|")}:
                failures.append({"id": r["id"], "written": r["written"], "spoken": r["spoken"], "got": got})
        suites[name] = {
            "data": data_hash(path),
            "total": len(rows),
            "passed": len(rows) - len(failures),
            "failures": failures,
        }
        print(f"{args.label} {name}: {suites[name]['passed']}/{len(rows)}")
    write_run("nemo", args.label, {"name": "NeMo-text-processing", "commit": git_commit(args.nemo)}, suites)


if __name__ == "__main__":
    main()
