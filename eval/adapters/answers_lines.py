"""Answers made elsewhere, replayed as a line filter for eval/tn_command.py: one text per line in, its answer out.

For a normalizer that cannot be run as a command here, its answers are collected first and replayed. The answers
are TSV files of `text<TAB>answer`; a text with no answer is an error, not a pass or a fail.

  python eval/adapters/answers_lines.py results/answers/tn/claude-code-subagents/*.tsv < texts.txt
"""

import argparse
import sys
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("answers", nargs="+", type=Path)
    args = p.parse_args()
    answers = {}
    for path in args.answers:
        for line in path.read_text(encoding="utf-8").splitlines():
            text, answer = line.split("\t")
            if answers.get(text, answer) != answer:
                raise ValueError(f"two answers for {text!r}")
            answers[text] = answer
    sys.stdout.reconfigure(encoding="utf-8")
    for text in sys.stdin.buffer.read().decode("utf-8").splitlines():
        print(answers[text])


if __name__ == "__main__":
    main()
