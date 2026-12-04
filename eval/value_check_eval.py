"""How well the value check (eval/value_check.py) works: on the references, on references with one value changed,
and on what the normalizers said. Writes results/VALUE_CHECK.md.

  python eval/value_check_eval.py

The check was frozen (committed) before this was first run on the normalizers' answers.
"""

import csv
import json
import random
import re

from common import ROOT
from tn import SUITES, load
from value_check import MONTHS, STEMS, TENS, UNITS, agrees, lower, word

OUT = ROOT / "results/VALUE_CHECK.md"
RUNS = ROOT / "results/runs"
ANSWERS = ROOT / "results/answers/tn"
LABELS = ANSWERS / "qwen2.5-72b-instruct-banking-labels.tsv"
NORMALIZERS = [
    ("Qwen 2.5 7B", "tn_qwen2.5-7b-instruct.json"),
    ("Qwen 2.5 72B", "tn_qwen2.5-72b-instruct.json"),
    ("Claude", ANSWERS / "claude-code-subagents"),
]
SEED = 20261204

REPLACE = {
    "unit": [w for w, v in UNITS.items() if v and w != "dörd"],
    "ten": list(TENS),
    "month": [w for w in MONTHS if not w.endswith("ğ")],
}


def mutate(text: str, rng: random.Random):
    """The text with one number word or month changed (or a "bin", "milyon", "yüz" left out), or None if it has
    none. The rest of the word, its suffix, is kept. Also whether the word changed is a number word as the check
    reads it: the mutation looks only at how a word starts, so it also changes "onay" to "yetmişay"."""
    words = text.split(" ")
    found = []
    for i, w in enumerate(words):
        lw = lower(w)
        for stem, kind, value in STEMS:
            if lw.startswith(stem) and kind in ("unit", "ten", "month", "scale", "hundred"):
                if kind == "unit" and value == 0:
                    break
                rest = lw[len(stem) :]
                if kind in ("scale", "hundred") and rest:
                    break
                found.append((i, stem, kind, rest))
                break
    if not found:
        return None
    i, stem, kind, rest = rng.choice(found)
    if kind in ("scale", "hundred"):
        new = None
    else:
        same = {s for s, v in (UNITS | TENS | MONTHS).items() if (UNITS | TENS | MONTHS)[stem] == v}
        new = rng.choice([w for w in REPLACE[kind] if w not in same]) + rest
    number = word(re.sub(r"[^\w]", "", words[i])) is not None
    words = words[:i] + ([new] if new else []) + words[i + 1 :]
    return " ".join(words), number


def references() -> list[str]:
    rows = [
        "| suite | accepted forms | refused | forms with one word changed | of them a number word | refused |",
        "|---|---|---|---|---|---|",
    ]
    rng = random.Random(SEED)
    total = [0, 0, 0, 0, 0]
    for name in SUITES:
        forms = [(r, s) for r in load(name) for s in r["spoken"].split("|")]
        refused = sum(not agrees(r["written"], s) for r, s in forms)
        changed = [(r, mutate(s, rng)) for r, s in forms]
        changed = [(r, m) for r, m in changed if m is not None]
        numbers = [(r, m) for r, (m, number) in changed if number]
        caught = sum(not agrees(r["written"], m) for r, m in numbers)
        counts = [len(forms), refused, len(changed), len(numbers), caught]
        rows.append(f"| {name} | " + " | ".join(map(str, counts)) + " |")
        for k, n in enumerate(counts):
            total[k] += n
    rows.append("| all | " + " | ".join(map(str, total)) + " |")
    return rows


def answers(source) -> dict[str, dict[str, str]]:
    """suite -> written text -> what the normalizer said. A run record keeps only the failures; for the items it
    passed, the first accepted form stands in for its answer."""
    out = {}
    if isinstance(source, str):
        run = json.loads((RUNS / source).read_text(encoding="utf-8"))
        for name in SUITES:
            got = {f["written"]: f["got"] for f in run["suites"][name]["failures"]}
            out[name] = {r["written"]: got.get(r["written"], r["spoken"].split("|")[0]) for r in load(name)}
        return out
    for name in SUITES:
        with open(source / f"{name}.tsv", encoding="utf-8", newline="") as fh:
            said = {row[0]: row[1] for row in csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)}
        out[name] = {r["written"]: said[r["written"]] for r in load(name)}
    return out


def failed(source) -> dict[str, set[str]]:
    """suite -> ids the normalizer failed, from its run record."""
    if isinstance(source, str):
        run = json.loads((RUNS / source).read_text(encoding="utf-8"))
    else:
        run = json.loads((RUNS / "tn_claude-code-subagents.json").read_text(encoding="utf-8"))
    return {name: {f["id"] for f in run["suites"][name]["failures"]} for name in SUITES}


def normalizers() -> list[str]:
    rows = [
        "| normalizer | suite | items | failed | refused by the check | of them failed | passed but refused |",
        "|---|---|---|---|---|---|---|",
    ]
    flagged_72b = set()
    for label, source in NORMALIZERS:
        said, bad = answers(source), failed(source)
        for name in SUITES:
            rows_ = load(name)
            refused = {r["id"] for r in rows_ if not agrees(r["written"], said[name][r["written"]])}
            if label == "Qwen 2.5 72B" and name == "banking":
                flagged_72b = refused
            rows.append(
                f"| {label} | {name} | {len(rows_)} | {len(bad[name])} | {len(refused)} | "
                f"{len(refused & bad[name])} | {len(refused - bad[name])} |"
            )
    return rows, flagged_72b


def labelled(flagged: set[str]) -> list[str]:
    with open(LABELS, encoding="utf-8", newline="") as fh:
        labels = {r["id"]: r["label"] for r in csv.DictReader(fh, delimiter="\t")}
    rows = ["| label of the failure | items | refused by the check |", "|---|---|---|"]
    for label, meaning in [
        ("value", "says a different amount, rate, date, time or number"),
        ("content", "drops or invents content (a percent, an acronym's expansion)"),
        ("form", "keeps the values; wording the suite does not accept"),
    ]:
        ids = {i for i, v in labels.items() if v == label}
        rows.append(f"| {label}: {meaning} | {len(ids)} | {len(ids & flagged)} |")
    passed = {r["id"] for r in load("banking")} - set(labels)
    rows.append(f"| passed | {len(passed)} | {len(passed & flagged)} |")
    missed = sorted(i for i, v in labels.items() if v == "value" and i not in flagged)
    return rows, missed


NOTE = (
    "A voice agent can let a model write out the numbers and check each answer before it is spoken: read the "
    "numbers back out of the spoken form and compare them with the digits of the written text "
    "(`eval/value_check.py`). If they differ, the sentence falls back to a rule reading. The check compares "
    "values, lira and kuruş, percent signs and minus signs, not wording.\n\n"
    "It was written against the references alone, and committed before it was run on the normalizers' answers. "
    "Its author had read the Qwen 2.5 72B banking failures, so the labelled count below is not blind; the forms "
    "with one word changed are: one number word or month in each accepted form is replaced by another (or a "
    '"bin", "milyon", "yüz" is left out), chosen at random with a fixed seed. A run record keeps only the failed '
    "items' answers, so for the Qwen runs an item they passed is checked on its reference.\n\n"
    'What it misses: all 17 changed forms it lets through leave out a "bin", "yüz" or "milyon" where the '
    'numbers left read as the same digits ("üç bin iki yüz elli" as "üç iki yüz elli", 3 and 250). Digit '
    "strings are compared whole so that a telephone number may be grouped in any way; this is the cost. What it "
    'refuses wrongly in Claude\'s answers: "kg/m2" read "kilogram bölü metrekare" (the 2 is not said), and a '
    'month-first date, 10/24/1980 as "yirmi dört ekim", which it accepts only when day and month are both 12 or '
    "less. Neither is a value error."
)


def main() -> None:
    ref = references()
    norm, flagged = normalizers()
    lab, missed = labelled(flagged)
    text = "\n".join(
        [
            "# Checking a normalizer's numbers",
            "",
            "Generated by `eval/value_check_eval.py`; do not edit by hand.",
            "",
            NOTE,
            "",
            "## References, and references with one word changed",
            "",
            *ref,
            "",
            "## What the normalizers said",
            "",
            *norm,
            "",
            "## Qwen 2.5 72B on the banking formats, by label (`results/answers/tn/" + LABELS.name + "`)",
            "",
            *lab,
            "",
            "Value errors the check lets through: " + (", ".join(missed) if missed else "none") + ".",
            "",
        ]
    )
    OUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
