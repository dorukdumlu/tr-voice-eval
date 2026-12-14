#!/bin/bash
# Usage: batch.sh <input file, one spoken sentence per line> [--rebuild]
# Prints "input -> lower_cased output | cased output" for each line, using a grammar cache.
cd "${NEMO:-$HOME/src/NeMo-tr-itn}" || exit 1
[ -n "$VENV" ] && source "$VENV/bin/activate"
export PYTHONPATH=$PWD
python - "$@" <<'PY' 2>&1 | grep -v "INFO\|WARNING\|^\["
import sys
from nemo_text_processing.inverse_text_normalization.inverse_normalize import InverseNormalizer
rebuild = "--rebuild" in sys.argv
lc = InverseNormalizer(lang="tr", input_case="lower_cased", cache_dir="/tmp/tritn_cache", overwrite_cache=rebuild)
ca = InverseNormalizer(lang="tr", input_case="cased", cache_dir="/tmp/tritn_cache", overwrite_cache=rebuild)
for line in open(sys.argv[1], encoding="utf-8"):
    t = line.strip()
    if t:
        print(f"{t} -> {lc.inverse_normalize(t, verbose=False)} | {ca.inverse_normalize(t, verbose=False)}")
PY
