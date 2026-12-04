"""How well the value check works, both versions (eval/value_check.py, eval/value_check_v2.py): on the references,
on references with one word changed, and on what the normalizers said. Writes results/VALUE_CHECK.md.

  python eval/value_check_eval.py

Each version was frozen (committed) before it was first run on the changed references and the normalizers' answers.
"""

import csv
import json
import random
import re

import value_check
import value_check_v2
from common import ROOT
from tn import SUITES, load
from value_check import MONTHS, STEMS, TENS, UNITS, lower, word

OUT = ROOT / "results/VALUE_CHECK.md"
RUNS = ROOT / "results/runs"
ANSWERS = ROOT / "results/answers/tn"
LABELS = ANSWERS / "qwen2.5-72b-instruct-banking-labels.tsv"
NORMALIZERS = [
    ("Qwen 2.5 7B", "tn_qwen2.5-7b-instruct.json"),
    ("Qwen 2.5 72B", "tn_qwen2.5-72b-instruct.json"),
    ("Claude", ANSWERS / "claude-code-subagents"),
]
CHECKS = [("v1", value_check.agrees), ("v2", value_check_v2.agrees)]
SEED = 20261204  # the changed forms version 1 was measured on; their misses are what version 2 was written for
SEED_V2 = 20261205  # drawn after version 2 was frozen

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


def references(seed: int) -> list[str]:
    names = [n for n, _ in CHECKS]
    rows = [
        "| suite | accepted forms | "
        + " | ".join(f"refused, {n}" for n in names)
        + " | forms with a number word changed | "
        + " | ".join(f"refused, {n}" for n in names)
        + " |",
        "|---|---|" + "---|" * len(names) + "---|" + "---|" * len(names),
    ]
    rng = random.Random(seed)
    total = [0] * (2 + 2 * len(names))
    for name in SUITES:
        forms = [(r, s) for r in load(name) for s in r["spoken"].split("|")]
        changed = [(r, mutate(s, rng)) for r, s in forms]
        numbers = [(r, m) for r, out in changed if out is not None for m, number in [out] if number]
        counts = [len(forms)]
        counts += [sum(not agrees(r["written"], s) for r, s in forms) for _, agrees in CHECKS]
        counts += [len(numbers)]
        counts += [sum(not agrees(r["written"], m) for r, m in numbers) for _, agrees in CHECKS]
        rows.append(f"| {name} | " + " | ".join(map(str, counts)) + " |")
        total = [a + b for a, b in zip(total, counts)]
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


def normalizers():
    rows = [
        "| normalizer | suite | items | failed | check | refused | of them failed | passed but refused |",
        "|---|---|---|---|---|---|---|---|",
    ]
    flagged_72b = {}
    for label, source in NORMALIZERS:
        said, bad = answers(source), failed(source)
        for name in SUITES:
            rows_ = load(name)
            for check, agrees in CHECKS:
                refused = {r["id"] for r in rows_ if not agrees(r["written"], said[name][r["written"]])}
                if label == "Qwen 2.5 72B" and name == "banking":
                    flagged_72b[check] = refused
                rows.append(
                    f"| {label} | {name} | {len(rows_)} | {len(bad[name])} | {check} | {len(refused)} | "
                    f"{len(refused & bad[name])} | {len(refused - bad[name])} |"
                )
    return rows, flagged_72b


def labelled(flagged: dict[str, set[str]]):
    with open(LABELS, encoding="utf-8", newline="") as fh:
        labels = {r["id"]: r["label"] for r in csv.DictReader(fh, delimiter="\t")}
    names = [n for n, _ in CHECKS]
    rows = [
        "| label of the failure | items | " + " | ".join(f"refused, {n}" for n in names) + " |",
        "|---|---|" + "---|" * len(names),
    ]
    for label, meaning in [
        ("value", "says a different amount, rate, date, time or number"),
        ("content", "drops or invents content (a percent, an acronym's expansion)"),
        ("form", "keeps the values; wording the suite does not accept"),
    ]:
        ids = {i for i, v in labels.items() if v == label}
        rows.append(
            f"| {label}: {meaning} | {len(ids)} | " + " | ".join(str(len(ids & flagged[n])) for n in names) + " |"
        )
    passed = {r["id"] for r in load("banking")} - set(labels)
    rows.append(f"| passed | {len(passed)} | " + " | ".join(str(len(passed & flagged[n])) for n in names) + " |")
    missed = {n: sorted(i for i, v in labels.items() if v == "value" and i not in flagged[n]) for n in names}
    return rows, missed


NOTE = (
    "A voice agent can let a model write out the numbers and check each answer before it is spoken: read the "
    "numbers back out of the spoken form and compare them with the digits of the written text. If they differ, the "
    "sentence falls back to a rule reading. The check compares values, lira and kuruş, percent signs and minus "
    "signs, not wording.\n\n"
    "Version 1 (`eval/value_check.py`) was written against the references alone, and committed before it was run "
    "on the normalizers' answers. Its author had read the Qwen 2.5 72B banking failures, so the labelled count "
    "below is not blind. The forms with a number word changed: one number word or month in each accepted form is "
    'replaced by another (or a "bin", "milyon", "yüz" is left out), chosen at random with a fixed seed. A run '
    "record keeps only the failed items' answers, so for the Qwen runs an item they passed is checked on its "
    "reference.\n\n"
    'Version 1 misses forms that leave out a "bin", "yüz" or "milyon" where the numbers left read as the same '
    'digits ("üç bin iki yüz elli" as "üç iki yüz elli", 3 and 250): it compares digit strings whole so that a '
    "telephone number may be grouped in any way. Version 2 (`eval/value_check_v2.py`) was written for those misses "
    "after they were seen: it keeps the break between two spoken numbers and allows it only inside a plain digit "
    'string with no lira, kuruş, percent sign or scale word next to it, which may be a code ("0850 222 0 333", '
    '"Dahili 1234"). An amount must be one spoken number. It was committed before it was run on any changed form '
    "or answer. On the first seed it is not blind; the second seed was drawn after it was committed.\n\n"
    "On the second seed version 2 lets through 7 forms. Five are a telephone number, a short code or a card's last "
    'digits grouped another way, which says the same digits ("üç otuz üç" for the 333 of "0850 222 0 333", "üç üç '
    'yüz kırk" for 3340): they are counted as misses because a word was changed, but the value is right. Two are '
    'value errors it cannot tell from a code: a year with no marker, "MS 735" as "yedi otuz beş", and an amount in a '
    'currency it does not read, "250 USD" as "iki elli dolar". It refuses no reference that version 1 accepts, and of '
    "the answers the suites accept only the two of Claude's that version 1 refuses too. On the normalizers' answers "
    "it refuses two more than version 1, both items the suites fail: a time and a rate read digit by digit where "
    'Turkish says one number ("11:26" as "on bir iki altı", '
    '"%4,57" as "dört virgül beş yedi").\n\n'
    'What version 1 refuses wrongly in Claude\'s answers, and version 2 as well: "kg/m2" read "kilogram bölü '
    'metrekare" (the 2 is not said), and a month-first date, 10/24/1980 as "yirmi dört ekim", which it accepts only '
    "when day and month are both 12 or less. Neither is a value error."
)


def main() -> None:
    ref = references(SEED)
    ref_v2 = references(SEED_V2)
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
            f"## References, and references with one number word changed (seed {SEED})",
            "",
            *ref,
            "",
            f"## The same, with a seed drawn after version 2 was committed (seed {SEED_V2})",
            "",
            *ref_v2,
            "",
            "## What the normalizers said",
            "",
            *norm,
            "",
            "## Qwen 2.5 72B on the banking formats, by label (`results/answers/tn/" + LABELS.name + "`)",
            "",
            *lab,
            "",
            *[f"Value errors {n} lets through: " + (", ".join(m) if m else "none") + "." for n, m in missed.items()],
            "",
        ]
    )
    OUT.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
