"""Share of "<number>. <word>" read as an ordinal by espeak-ng, on the corpus in data/ordinals.

Before a lower-case word a number with a dot is an ordinal in edited text (in this corpus every case is), so
"read as an ordinal" is the target there. Before a capitalised word it is usually an ordinal too ("3. Lig",
"9. Ordu"), but some are a year that ends a sentence, so that share is reported, not scored.

  python eval/ordinals.py --espeak /path/to/espeak-ng/build --label upstream
"""

import argparse
import csv
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--espeak", type=Path, required=True, help="espeak-ng build directory")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()
    exe, env = str(args.espeak / "src/espeak-ng"), dict(os.environ, ESPEAK_DATA_PATH=str(args.espeak))

    def x(text):
        out = subprocess.run([exe, "-xq", "-v", "tr", text], env=env, capture_output=True, text=True).stdout
        return " ".join(out.split())

    with open(ROOT / "data/ordinals/occurrences.tsv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))  # contexts contain quotes
    lower = {}
    upper = 0
    for r in rows:
        word = re.sub(r"[^\wçğıöşüâîû]+$", "", r["next_word"])
        if word[:1].islower():
            lower[(r["number"], word)] = lower.get((r["number"], word), 0) + 1
        elif word[:1].isupper():
            upper += 1

    hit = total = 0
    for (number, word), count in lower.items():
        full, alone = x(f"{number}. {word}"), x(word)
        prefix = full[: -len(alone)] if alone and full.endswith(alone) else full
        total += count
        hit += count * ("ndZ'" in prefix)  # every Turkish ordinal suffix (-ncı/-nci/-ncu/-ncü) ends in [ndZ]
    result = {
        "lower_case_total": total,
        "lower_case_ordinal": hit,
        "upper_case_total": upper,
        "all_occurrences": len(rows),
    }
    out_dir = ROOT / "results/runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / f"ordinals_{args.label}.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1)
    print(
        f"{args.label}: {hit}/{total} read as ordinal before a lower-case word; "
        f"{upper} of {len(rows)} occurrences are before a capitalised word"
    )


if __name__ == "__main__":
    main()
