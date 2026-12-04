"""Score any text normalizer that runs as a command: written text in, text for the speech synthesizer out.

The command reads UTF-8 text on stdin, one item per line, and writes one line per item on stdout, in the same
order. It is started once per suite. Nothing else is assumed about it: it can be a rule engine, a model behind an
API, or a script around a library. `eval/adapters/` has examples.

  python eval/tn_command.py --label my-normalizer --name "My normalizer 1.2" -- ./normalize --lang tr
  python eval/tn_command.py --label nemo-pr547 --suites assistant banking -- \\
      python eval/adapters/nemo_lines.py --nemo ~/src/NeMo-text-processing

The result is results/runs/tn_<label>.json. The number, money and date/time references were drafted with NeMo
(NVIDIA/NeMo-text-processing#547) and checked by hand, so they do not score NeMo independently; a NeMo run should
leave them out.
"""

import argparse
import re
import subprocess
from pathlib import Path

from common import write_run
from tn import SUITES, score

# the record is published: home directories are left out, Linux, Windows and WSL ones
HOME = re.compile(
    re.escape(str(Path.home())) + r"|(?i:[a-z]:\\users\\[^\\]+|\\\\wsl\.localhost\\[^\\]+\\home\\[^\\]+)"
)


def without_home(arg: str) -> str:
    return HOME.sub("~", arg)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--label", required=True, help="name of this system in the results")
    p.add_argument("--name", help="what the system is, with its version, for the record")
    p.add_argument("--suites", nargs="+", choices=list(SUITES), default=list(SUITES))
    p.add_argument("command", nargs=argparse.REMAINDER, help="the command, after --")
    args = p.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        p.error("give the command after --")

    def run(texts: list[str]) -> list[str]:
        if any("\n" in t for t in texts):
            raise ValueError("an item has a line break")
        out = subprocess.run(command, input="\n".join(texts) + "\n", capture_output=True, text=True, encoding="utf-8")
        if out.returncode != 0:
            raise RuntimeError(f"{command[0]} exited with {out.returncode}:\n{out.stderr[-2000:]}")
        return out.stdout.splitlines()

    suites = {}
    for name in args.suites:
        suites[name] = score(name, run)
        print(f"{args.label} {name}: {suites[name]['passed']}/{suites[name]['total']}")
    shown = [without_home(c) for c in command]
    write_run("tn", args.label, {"name": args.name or shown[0], "command": shown}, suites)


if __name__ == "__main__":
    main()
