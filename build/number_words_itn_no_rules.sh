#!/bin/bash
set -e
S=$1
cd "${NEMO:-$HOME/src/NeMo-tr-itn}"
[ -d "${NEMO:-$HOME/src/NeMo-tr-itn}-no-rules" ] || git worktree add --detach "${NEMO:-$HOME/src/NeMo-tr-itn}-no-rules" 831d9d42
cd "${NEMO:-$HOME/src/NeMo-tr-itn}-no-rules"
git checkout -q -- .
python3 $S/build/number_words_no_rules.py nemo_text_processing/inverse_text_normalization/tr/taggers/cardinal.py
git diff --stat
[ -n "$VENV" ] && source "$VENV/bin/activate"
export PYTHONPATH=$PWD
python - $S/data/number-words/itn_in.txt <<'PY' 2>&1 | grep -v "INFO\|WARNING\|^\["
import sys
from nemo_text_processing.inverse_text_normalization.inverse_normalize import InverseNormalizer
lc = InverseNormalizer(lang="tr", input_case="lower_cased", cache_dir="/tmp/tritn_base_cache", overwrite_cache=True)
for line in open(sys.argv[1], encoding="utf-8"):
    t = line.strip()
    if t:
        print(f"{t} -> {lc.inverse_normalize(t, verbose=False)}")
PY
