"""Claude through the Claude Code CLI as a text normalizer, for eval/tn_command.py: one text per line in, one out.

The same instruction as claude_lines.py (tn_prompt.py), for when there is a Claude Code sign-in and no API key.
Each text is a separate `claude -p` with that instruction as the whole system prompt, no tools, in an empty
directory, and not saved as a session. Claude Code still adds its own context to a request (the date, and the
user's CLAUDE.md files unless they are left out), so this is close to, not the same as, a bare API request.

  python eval/adapters/claude_code_lines.py --claude claude.exe [--model claude-opus-5-5] < texts.txt
"""

import argparse
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from tn_prompt import SYSTEM


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--claude", default="claude", help="the Claude Code CLI")
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    empty = tempfile.mkdtemp(prefix="tn-claude-")

    def normalize(text: str) -> str:
        out = subprocess.run(
            [
                args.claude,
                "-p",
                "--model",
                args.model,
                "--effort",
                args.effort,
                "--tools",
                "",
                "--no-session-persistence",
                "--system-prompt",
                SYSTEM,
                text,
            ],
            cwd=empty,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        if out.returncode != 0:
            raise RuntimeError(f"claude exited with {out.returncode}: {(out.stdout + out.stderr)[-500:]}")
        return " ".join(out.stdout.split())  # one line out per line in

    texts = sys.stdin.buffer.read().decode("utf-8").splitlines()
    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(normalize, texts))
    sys.stdout.reconfigure(encoding="utf-8")
    for said in results:
        print(said)


if __name__ == "__main__":
    main()
