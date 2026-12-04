"""The value check on the references: every accepted spoken form should agree with its written text.

python eval/value_check_refs.py            # counts, and every reference the check refuses
"""

import sys

from tn import SUITES, load
from value_check import agrees, pattern, values


def refused() -> dict[str, list[tuple[dict, str]]]:
    out = {}
    for name in SUITES:
        out[name] = [(r, s) for r in load(name) for s in r["spoken"].split("|") if not agrees(r["written"], s)]
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for name, bad in refused().items():
        forms = sum(len(r["spoken"].split("|")) for r in load(name))
        print(f"{name}: {len(bad)} of {forms} accepted forms refused")
        for r, s in bad:
            print(f"  {r['id']}  {r['written']}\n    {s}\n    {pattern(r['written'])}\n    {values(s)}")


if __name__ == "__main__":
    main()
