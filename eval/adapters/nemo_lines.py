"""NeMo text normalization (lang=tr) as a line filter, for eval/tn_command.py: one text per line in, one out.

python eval/adapters/nemo_lines.py --nemo /path/to/NeMo-text-processing < texts.txt
"""

import argparse
import sys
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--nemo", type=Path, required=True, help="NeMo-text-processing checkout with the tr grammar")
    args = p.parse_args()
    sys.path.insert(0, str(args.nemo))
    from nemo_text_processing.text_normalization.normalize import Normalizer

    normalizer = Normalizer(input_case="cased", lang="tr", cache_dir=None)
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin.buffer.read().decode("utf-8").splitlines():
        print(normalizer.normalize(line, punct_post_process=True), flush=True)


if __name__ == "__main__":
    main()
