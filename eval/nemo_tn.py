"""Score NeMo text normalization (lang=tr) on the assistant suite.

The number suite's references are NeMo's own output, checked by hand, so NeMo is not scored against them; its
result on that set comes from the labelling (data/numbers/README.md). Text is compared after lower-casing and
dropping punctuation, so "Saat on yedi otuz." and "saat on yedi otuz" match.

  python eval/nemo_tn.py --nemo /path/to/NeMo-text-processing --label nemo-tr
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def plain(text: str) -> str:
    text = text.replace("İ", "i").replace("I", "ı").lower()
    return " ".join(re.sub(r"[^\wçğıöşü]+", " ", text).split())


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--nemo", type=Path, required=True, help="NeMo-text-processing checkout with the tr grammar")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()
    sys.path.insert(0, str(args.nemo))
    from nemo_text_processing.text_normalization.normalize import Normalizer

    normalizer = Normalizer(input_case="cased", lang="tr", cache_dir=None)
    with open(ROOT / "data/assistant/formats.tsv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    failures = []
    for r in rows:
        got = normalizer.normalize(r["written"], punct_post_process=True)
        if plain(got) not in {plain(s) for s in r["spoken"].split("|")}:
            failures.append({"category": r["category"], "written": r["written"], "spoken": r["spoken"], "got": got})
    out_dir = ROOT / "results/runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"nemo_{args.label}_assistant_failures.json", "w", encoding="utf-8") as fh:
        json.dump(failures, fh, ensure_ascii=False, indent=1)
    with open(out_dir / f"nemo_{args.label}.json", "w", encoding="utf-8") as fh:
        json.dump({"assistant": {"total": len(rows), "passed": len(rows) - len(failures)}}, fh, indent=1)
    print(f"{args.label} assistant: {len(rows) - len(failures)}/{len(rows)}")


if __name__ == "__main__":
    main()
