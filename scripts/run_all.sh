#!/bin/bash
# Rerun the evals and rebuild results/RESULTS.md.
#
# espeak-ng is built from the commits pinned below (in $WORK, default /tmp/tr-voice-eval). NeMo and Home Assistant
# need checkouts and a Python that can run them; each part runs only when its variables are set:
#
#   NEMO=~/src/NeMo-text-processing NEMO_PYTHON=~/venvs/ntp/bin/python \
#   TN_PYTHON=~/venvs/tn/bin/python \
#   INTENTS_UPSTREAM=~/src/intents-main INTENTS_CHANGED=~/src/intents-tr INTENTS_PYTHON=~/venvs/intents/bin/python \
#   scripts/run_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-/tmp/tr-voice-eval}
PY=${PYTHON:-python3}

ESPEAK_UPSTREAM=ee9fa7cc4704d683020526f47a9655f14c8d5f4c  # espeak-ng master, 2026-11-19
ESPEAK_PR2724=f31ad3fa7d40297c9fff1ded213ffdc153b03e76    # espeak-ng/espeak-ng#2724, Turkish ordinals
# Local branches, not on GitHub yet: built only with ESPEAK_REPO pointing at a clone that has them and
# ESPEAK_LOCAL=1. ordinalBeforeCapital is on top of #2724; the minus sign, the units and numberSuffixes are on top
# of upstream. ESPEAK_SUFFIX_FIRST is the first version of numberSuffixes, on top of the units, kept to show the
# stress it got wrong. ESPEAK_SUFFIX_UNITS is numberSuffixes with the units on top; ESPEAK_MONEY_AMOUNTS adds lira
# and kuruş and ESPEAK_MONEY a currency sign before the number. ESPEAK_DATETIME is dates and times on top of
# numberSuffixes alone.
ESPEAK_CAPITAL_COMMIT=246639a
ESPEAK_MINUS_COMMIT=3775e5c
ESPEAK_UNITS_COMMIT=bd34864
ESPEAK_SUFFIX_FIRST_COMMIT=7a158c7
ESPEAK_SUFFIX_COMMIT=053d21b
ESPEAK_SUFFIX_UNITS_COMMIT=61012a1
ESPEAK_MONEY_AMOUNTS_COMMIT=18ec12d
ESPEAK_MONEY_COMMIT=c0dfa8d
ESPEAK_DATETIME_COMMIT=28c1557

builds=("espeak-upstream $ESPEAK_UPSTREAM" "espeak-pr2724 $ESPEAK_PR2724")
if [ -n "${ESPEAK_LOCAL:-}" ]; then
    builds+=("espeak-capital $(git -C "${ESPEAK_REPO:?}" rev-parse "$ESPEAK_CAPITAL_COMMIT")")
    builds+=("espeak-minus $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_MINUS_COMMIT")")
    builds+=("espeak-units $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_UNITS_COMMIT")")
    builds+=("espeak-suffix $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_SUFFIX_FIRST_COMMIT")")
    builds+=("espeak-suffix-solo $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_SUFFIX_COMMIT")")
    builds+=("espeak-suffix-units $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_SUFFIX_UNITS_COMMIT")")
    builds+=("espeak-money-amounts $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_MONEY_AMOUNTS_COMMIT")")
    builds+=("espeak-money $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_MONEY_COMMIT")")
    builds+=("espeak-datetime $(git -C "$ESPEAK_REPO" rev-parse "$ESPEAK_DATETIME_COMMIT")")
fi
for pair in "${builds[@]}"; do
    set -- $pair
    scripts/build_espeak.sh "$2" "$WORK/$1"
    $PY eval/frontend.py --espeak "$WORK/$1/build" --label "$1"
    $PY eval/suffix_check.py --espeak "$WORK/$1/build" --label "$1"
    case $1 in  # the ordinal suite says nothing about the branches that do not have #2724
        espeak-upstream | espeak-pr2724 | espeak-capital) $PY eval/ordinals.py --espeak "$WORK/$1/build" --label "$1" ;;
    esac
done

if [ -n "${NEMO:-}" ]; then
    "${NEMO_PYTHON:?set NEMO_PYTHON too}" eval/nemo_tn.py --nemo "$NEMO" --label nemo-pr547
fi

# Claude's answers were collected once (eval/adapters/claude_code_lines.py needs a sign-in, claude_lines.py an API
# key) and are replayed; num2words runs when TN_PYTHON has it.
(cd eval && $PY tn_command.py --label claude-code-subagents \
    --name "Claude Opus 5.5 as Claude Code subagents, one batch per suite" \
    -- $PY adapters/answers_lines.py ../results/answers/tn/claude-code-subagents/*.tsv)
if [ -n "${TN_PYTHON:-}" ]; then
    (cd eval && "$TN_PYTHON" tn_command.py --label num2words --name "num2words 0.5.14, numbers only" \
        -- "$TN_PYTHON" adapters/num2words_lines.py)
fi

if [ -n "${INTENTS_UPSTREAM:-}" ]; then
    $PY eval/ha_intents.py --intents "$INTENTS_UPSTREAM" --python "${INTENTS_PYTHON:?}" --label ha-upstream
    $PY eval/ha_intents.py --intents "${INTENTS_CHANGED:?}" --python "$INTENTS_PYTHON" --label ha-pr4378-date
    # Home Assistant itself, in Docker (a few minutes): set E2E=1
    if [ -n "${E2E:-}" ]; then
        mkdir -p "$WORK/ha-out"
        docker run --rm -v "$INTENTS_UPSTREAM":/intents:ro -v "$PWD/eval/ha":/e2e:ro -v "$WORK/ha-out":/out \
            python:3.14 bash /e2e/run.sh test_tr_responses.py
        $PY eval/ha_responses.py --answers "$WORK/ha-out/ha_responses.json" --intents "$INTENTS_UPSTREAM" \
            --label ha-upstream
        if [ -n "${INTENTS_CLIMATE:-}" ]; then  # OHF-Voice/intents#4383
            mkdir -p "$WORK/ha-out-climate"
            docker run --rm -v "$INTENTS_CLIMATE":/intents:ro -v "$PWD/eval/ha":/e2e:ro -v "$WORK/ha-out-climate":/out \
                python:3.14 bash /e2e/run.sh test_tr_responses.py
            $PY eval/ha_responses.py --answers "$WORK/ha-out-climate/ha_responses.json" --intents "$INTENTS_CLIMATE" \
                --label ha-climate-tr
        fi
    fi
fi

$PY eval/value_check_eval.py > /dev/null
$PY eval/report.py > /dev/null
echo "results/RESULTS.md updated"
