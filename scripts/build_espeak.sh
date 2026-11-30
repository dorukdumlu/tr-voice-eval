#!/bin/bash
# Build espeak-ng at one commit into a directory, without installing it:
#
#   scripts/build_espeak.sh <commit> <dir>
#
# The binary is <dir>/build/src/espeak-ng and its data <dir>/build/espeak-ng-data, which is what eval/frontend.py
# and eval/ordinals.py take as --espeak <dir>/build. The commit is fetched from espeak-ng/espeak-ng; GitHub serves
# commits of open pull requests from there too. ESPEAK_REPO points elsewhere, e.g. a local clone.
set -euo pipefail
commit=$1
dir=$2
repo=${ESPEAK_REPO:-https://github.com/espeak-ng/espeak-ng.git}

if [ -x "$dir/build/src/espeak-ng" ] && [ "$(git -C "$dir" rev-parse HEAD)" = "$commit" ]; then
    echo "espeak-ng $commit already built in $dir"
    exit 0
fi
rm -rf "$dir"
git init -q "$dir"
git -C "$dir" fetch -q --depth 1 "$repo" "$commit"
git -C "$dir" -c advice.detachedHead=false checkout -q FETCH_HEAD
log="$dir/build.log"
if ! { cmake -S "$dir" -B "$dir/build" -DCMAKE_BUILD_TYPE=Release && cmake --build "$dir/build" -j "$(nproc)"; } > "$log" 2>&1
then
    tail -40 "$log"
    exit 1
fi
"$dir/build/src/espeak-ng" --version
