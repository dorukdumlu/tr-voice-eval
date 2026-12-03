"""Score NeMo text normalization (lang=tr) on the assistant and banking suites.

The number suite's references are NeMo's own output, checked by hand, so NeMo is not scored against them; its
result on that set comes from the labelling (data/numbers/README.md). Text is compared after lower-casing and
dropping punctuation, so "Saat on yedi otuz." and "saat on yedi otuz" match.

  python eval/nemo_tn.py --nemo /path/to/NeMo-text-processing --label nemo-pr547
"""

import argparse
import sys
from pathlib import Path

from common import git_commit, write_run
from tn import score

SUITES = ["assistant", "banking"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--nemo", type=Path, required=True, help="NeMo-text-processing checkout with the tr grammar")
    p.add_argument("--label", required=True, help="name of this system in the results")
    args = p.parse_args()
    sys.path.insert(0, str(args.nemo))
    from nemo_text_processing.text_normalization.normalize import Normalizer

    normalizer = Normalizer(input_case="cased", lang="tr", cache_dir=None)
    suites = {}
    for name in SUITES:
        suites[name] = score(name, lambda texts: [normalizer.normalize(t, punct_post_process=True) for t in texts])
        print(f"{args.label} {name}: {suites[name]['passed']}/{suites[name]['total']}")
    write_run("nemo", args.label, {"name": "NeMo-text-processing", "commit": git_commit(args.nemo)}, suites)


if __name__ == "__main__":
    main()
