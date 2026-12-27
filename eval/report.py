"""Collect results/runs/*.json into results/RESULTS.md.

Every share comes with a 95% Wilson interval. Where a change is compared with the system it changes, the table
also counts the items it fixed and the items it broke: on the same items that is a stronger statement than two
overlapping intervals.
"""

import json

from common import ROOT, RUNS, paired, wilson

SUITE_NAMES = {
    ("frontend", "numbers"): "sentences with numbers (Wikipedia, Wikinews)",
    ("frontend", "assistant"): "assistant formats (written here)",
    ("frontend", "banking"): "banking and call-centre formats (written here, frozen before scoring)",
    ("frontend", "money"): "sentences with amounts of money (Wikipedia, Wikinews; held out)",
    ("frontend", "datetime"): "sentences with dates and times in digits (Wikipedia, Wikinews; held out)",
    ("frontend", "suffixes_dev"): "number + apostrophe + suffix, dev half",
    ("frontend", "suffixes_test"): "number + apostrophe + suffix, held-out half",
    ("frontend", "suffixes_thousands"): "number with thousands dots + suffix",
    ("suffix_check", "native_sample"): "number + suffix, sample checked by a native speaker",
    ("ordinals", "lower_case"): "ordinals before a lower-case word (occurrences)",
    ("ordinals", "capitalised"): "capitalised, sample the rule was written on",
    ("ordinals", "capitalised_test"): "capitalised, held-out sample",
    ("nemo", "assistant"): "assistant formats (written here)",
    ("nemo", "banking"): "banking and call-centre formats (written here, frozen before scoring)",
    ("ha", "intents"): "time and date questions, and non-questions",
    ("ha_responses", "responses"): "answers with realistic entities (thermostat, covers)",
}
SUB_NAMES = {
    "ordinal": "of which ordinals",
    "cardinal": "of which not ordinals",
    "sounds": "of which the sounds are right",
    "one_word": "of which the suffix is joined to the number",
    "stress": "of which the stress is on the right syllable",
    "corpus": "from the corpus",
    "native": "native phrasings",
    "stt": "speech-to-text shapes",
    "negative": "must not match",
}
COMPARISONS = [
    (
        "Reading numbers: espeak-ng, Piper's phonemizer",
        ["frontend", "ordinals"],
        "espeak-upstream",
        "espeak-pr2724",
        "",
    ),
    (
        "Ordinals before a capital: espeak-ng ordinalBeforeCapital",
        ["ordinals"],
        "espeak-pr2724",
        "espeak-capital",
        "The rule was written against the first sample; the held-out sample was drawn and labelled before it was "
        "run, and is reported as measured. The branch is public: "
        "https://github.com/dorukdumlu/espeak-ng/tree/tr-ordinal-capital.",
    ),
    (
        "Minus sign: espeak-ng tr_rules (local branch)",
        ["frontend"],
        "espeak-upstream",
        "espeak-minus",
        'Only `a31` isolates the minus sign; `a07` has it too but still fails on "°C". The branch is not '
        "public yet.",
    ),
    (
        "Units: espeak-ng tr_list (local branch)",
        ["frontend"],
        "espeak-upstream",
        "espeak-units",
        'km, cm, mm, kg, mg, dk, kWh and TL read in full, and °C as "derece". A unit with an apostrophe suffix '
        '("5 TL\'nin", "3 km\'lik") is still spelled out. The branch is not public yet.',
    ),
    (
        "Suffixes after numbers: espeak-ng numberSuffixes (local branch)",
        ["frontend", "suffix_check"],
        "espeak-upstream",
        "espeak-suffix-solo",
        "The readings of the suffix suite are built with the inflection module the C code was ported from, so a full "
        "score there shows that the port applies the same rules, not that the rules are right. The checked sample is "
        "the test of the rules: a native speaker confirmed the reading of each case and the stressed syllable. The "
        "stress labels were drafted from the stress rule before they were confirmed, so they are not an independent "
        'labelling. Through Piper, by ear, the change is heard where it changes the sounds ("dört dür" becomes '
        '"dörttür"); in most pairs there is no difference to hear (`data/audio`). The branch is on top of upstream and '
        "is not public yet.",
    ),
    (
        "Amounts of money: lira and kuruş in espeak-ng numberSuffixes (local branch)",
        ["frontend"],
        "espeak-suffix-units",
        "espeak-money-amounts",
        "Both builds have numberSuffixes and the units. An amount followed by its currency (TL, TRY, ₺, USD, $, EUR, "
        '€) is read with lira and kuruş: "1.250,50 TL" is "bin iki yüz elli lira elli kuruş", "100 TL\'den" "yüz '
        'liradan". The money sentences it leaves are mostly signs written before the number ("₺1.500"), which the '
        "next change reads. The branch is not public yet.",
    ),
    (
        "A currency sign before the number in espeak-ng numberSuffixes (local branch)",
        ["frontend"],
        "espeak-money-amounts",
        "espeak-money",
        '"₺1.500" is read "bin beş yüz lira", "₺10,7 milyon" "on virgül yedi milyon lira". The rule for amounts was '
        "written against the banking suite; the money suite was drawn and its readings checked before it was "
        "written, and was run once, on the two changes together (f68d8e7): 74/76, as here. Splitting them for "
        'review, a test with a sign after one number and before the next ("49,90 ₺ 250 USD") showed the sign moved '
        "to the second number; that is fixed, and the scores did not change. The two money sentences left have "
        '"TL" with a suffix after "milyon" or "trilyon" ("60 milyar 950 milyon TL\'lik"), which the rule does not '
        "reach: the currency is not next to the number. In the banking suite the amounts left are a minus sign "
        '("-150,00 TL"), which this branch does not have. The branch is not public yet.',
    ),
    (
        "Dates and times: day and month by name, hours and minutes, in espeak-ng numberSuffixes (local branch)",
        ["frontend"],
        "espeak-suffix-solo",
        "espeak-datetime",
        '"15.01.2027" is read "on beş ocak iki bin yirmi yedi", "17:00" "on yedi", "10:09\'da" "on sıfır dokuzda"; '
        '"14.30" is a time only after "saat" or with a suffix. The rule was written against the banking suite and '
        "frozen before the date and time suite was drawn, and was run on it once, on top of the money changes "
        '(071ac93): 96/98. The two sentences it failed were errors in the references, not in the rule: "saat '
        '22.05" and "saat 20.10" had been drafted with "virgül" and missed when they were checked. They are '
        "corrected, and the table is against the corrected suite. Later, reading Claude's answers, the reference of "
        '"05/06/1979" was changed to "altı mayıs": the same sentence has "10/24/1980", so the date is written '
        "month first. The rule reads day first, which is the one sentence it fails now. The branch is now on top "
        "of numberSuffixes alone, with the same code. It is not public yet.",
    ),
    (
        "Stress of the suffix: first version of numberSuffixes against the current one",
        ["suffix_check"],
        "espeak-suffix",
        "espeak-suffix-solo",
        "The first version put the stress on the last vowel of every suffix, also on the parts that never take it in "
        'Turkish: -ki, the clitic -(y)lA and -CA after the plural. "2019\'daki" came out as "dokuzdaKİ" instead of '
        '"dokuzDAki", "2\'yle" as "ikiyLE" instead of "iKİYle". Every failure of the first version is one of these.',
    ),
    ("Understanding the question: Home Assistant intents", ["ha"], "ha-upstream", "ha-pr4378-date", ""),
    (
        "What Home Assistant says back",
        ["ha_responses"],
        "ha-upstream",
        "ha-climate-tr",
        "Measured end to end in Home Assistant with a voice satellite in the room; the recorded answers are in "
        "`results/answers/`.",
    ),
]
SINGLES = [
    (
        "Text normalization: NeMo",
        ["nemo"],
        "nemo-pr547",
        "NeMo is not scored on the number suite: those references are its own output, checked by hand. In that "
        "labelling 185 of 200 sentences were fully correct; see `data/numbers/README.md`. On the banking suite, 11 of "
        'the 17 failures are acronyms left as written (EFT, KKDF, SMS, the plate\'s "ABC"), which the speech front '
        'end may still read right. The other 6 are read wrong: "7/24" and the card expiry "12/29" as fractions '
        '("yirmi dörtte yedi"), an account number as one number and an IBAN\'s groups as numbers, "-150,00" '
        'with "virgül sıfır", and "+" left as a symbol.',
    ),
]


NORMALIZERS = [
    ("tn", "num2words", "num2words"),
    ("tn", "qwen2.5-7b-instruct", "Qwen 2.5 7B"),
    ("tn", "qwen2.5-72b-instruct", "Qwen 2.5 72B"),
    ("tn", "claude-code-subagents", "Claude"),
    ("nemo", "nemo-pr547", "NeMo"),
]
TN_SUITES = ["numbers", "assistant", "banking", "money", "datetime"]
TN_NOTE = (
    "Each system gets the written text and must return what a speech synthesizer reads. The number, assistant "
    "and banking suites are compared whole; the money and date/time suites only on their amounts or dates and "
    "times, since their references leave the other numbers as digits (`eval/tn.py`). NeMo is not scored on the "
    "number, money and date/time suites, whose references were drafted with it, and the assistant and banking "
    "suites were written by the author of its Turkish grammar. num2words replaces numbers and nothing else, and "
    'writes a Turkish number as one word ("binikiyüzelli"); with spaces ignored it passes 149 of the 185 number '
    "sentences. Claude (Opus 5.5) ran as Claude Code subagents, one batch per suite, with one short instruction "
    "that does not give away the suites' conventions; its answers are in `results/answers/tn/`. Of its failures, "
    '6 are misreadings (a suffix written apart, "haziran da"; "ef" for the F of KKDF), and most of the rest '
    "are conventions of the suites: the number suite leaves acronyms as written where Claude spells them out "
    '("a be de"), and "Türk lirası" before kuruş is not accepted. Reading its answers also showed seven '
    'references that were too strict or wrong ("ila" in a range, "fifty Cent", a month-first date); they '
    "were changed and every system was scored again. Qwen 2.5 7B Instruct (4-bit) ran on Ollama on an 8 GB laptop "
    "GPU with the same instruction, one request at a time: median 0.84 s per sentence, 1.86 s at the 90th "
    'percentile. It does not only fail more, it reads amounts as other amounts ("1.250,50 TL" as "bir bin beş '
    'yüz kuruş elli TL", "1975\'te" as "yüz yedi milyon yedi bin beşte") and adds words; a model of this size '
    "is a lower bound, not what a bank would run on its own servers. Qwen 2.5 72B Instruct, the same family at "
    "the size a bank could host, 4-bit on one A100 80 GB, with the same instruction: median 1.97 s per sentence "
    "and 3.69 s at the 90th percentile, including the network round trip to the server. It fails less, the same "
    'way: in 20 of the 102 banking formats it says a different amount, rate, date, time or number ("1.250,50 '
    'TL" as "bir bin iki yüz elli kuruş", a 2027 date with "bin yirmi yedi", "10:15" as "on bir beş"), and it '
    'expands acronyms into names that do not exist ("BSMV" as "Birleşik Şirketler Madencilik ve '
    "Taşınmazlar\"). Claude's latency and cost were not measured."
)


def tn_rows(runs: dict) -> list[str]:
    """One row per suite, one column per text normalizer."""
    found = [(name, runs.get((kind, label))) for kind, label, name in NORMALIZERS]
    found = [(name, r) for name, r in found if r]
    if not found:
        return []
    rows = ["| suite | " + " | ".join(name for name, _ in found) + " |", "|---" * (len(found) + 1) + "|"]
    for suite in TN_SUITES:
        cells = []
        for _, r in found:
            s = r["suites"].get(suite)
            cells.append(share(s["passed"], s["total"]) if s else "not scored")
        rows.append(f"| {SUITE_NAMES.get(('frontend', suite), suite)} | " + " | ".join(cells) + " |")
    return rows


def load_runs() -> dict:
    runs = {}
    for path in sorted(RUNS.glob("*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        runs[(r["kind"], r["label"])] = r
    return runs


def percent(passed: int, total: int) -> str:
    """One decimal; 100.0 and 0.0 only when they are exact, so 6129/6131 shows as 99.9."""
    p = round(100 * passed / total, 1)
    if passed < total:
        p = min(p, 99.9)
    if passed > 0:
        p = max(p, 0.1)
    return f"{p:.1f}"


def share(passed: int, total: int) -> str:
    lo, hi = wilson(passed, total)
    return f"{passed}/{total} ({percent(passed, total)}%, {100 * lo:.1f}–{100 * hi:.1f})"


def short(system: dict) -> str:
    commit = system.get("commit") or "unknown"
    return commit[:9] + (" (dirty)" if commit.endswith("-dirty") else "")


def describe(system: dict) -> str:
    text = f"{system['name']} {short(system)}"
    if "homeassistant" in system:
        text += f", Home Assistant {system['homeassistant']}"
    return text


def suite_rows(kind: str, before: dict, after: dict | None) -> list[str]:
    rows = []
    for name, b in before["suites"].items():
        a = after["suites"][name] if after else None
        cells = [SUITE_NAMES.get((kind, name), name), share(b["passed"], b["total"])]
        if a:
            if a["data"] != b["data"]:
                raise SystemExit(f"{kind}/{name}: the two runs were measured on different data")
            d = paired(b, a)
            cells += [share(a["passed"], a["total"]), str(d["fixed_count"]), str(d["broken_count"])]
        rows.append("| " + " | ".join(cells) + " |")
        subs = b.get("by_label") or b.get("by_origin") or {}
        for sub, s in subs.items():
            cells = ["&nbsp;&nbsp;" + SUB_NAMES.get(sub, sub), share(s["passed"], s["total"])]
            if a:
                t = (a.get("by_label") or a.get("by_origin"))[sub]
                cells += [share(t["passed"], t["total"]), "", ""]
            rows.append("| " + " | ".join(cells) + " |")
    return rows


def answer_rows(before: dict, after: dict) -> list[str]:
    """For the response suite: what was said, before and after, wherever either run failed."""
    if "responses" not in before["suites"]:
        return []
    b = {f["id"]: f for f in before["suites"]["responses"]["failures"]}
    a = {f["id"]: f for f in after["suites"]["responses"]["failures"]}
    rows = []
    for i in sorted(set(b) | set(a)):
        question = (b.get(i) or a[i])["question"]
        said = [f'"{x[i]["got"]}"' if i in x else "accepted" for x in (b, a)]
        rows.append(f'| &nbsp;&nbsp;{i} "{question}" | {said[0]} | {said[1]} | | |')
    return rows


def main() -> None:
    runs = load_runs()
    lines = [
        "# Results",
        "",
        "Generated by `eval/report.py` from `results/runs/`. Shares are passed/total, the percentage, and a 95% "
        "Wilson interval. *fixed* and *broken* count the same items passing in one run and failing in the other.",
    ]
    for title, kinds, before_label, after_label, note in COMPARISONS:
        found = [(k, runs.get((k, before_label)), runs.get((k, after_label))) for k in kinds]
        found = [(k, b, a) for k, b, a in found if b and a]
        if not found:
            continue
        b0, a0 = found[0][1], found[0][2]
        lines += [
            "",
            f"## {title}",
            "",
            f"*before*: `{before_label}`, {describe(b0['system'])}; *after*: `{after_label}`, {short(a0['system'])}.",
            "",
            "| suite | before | after | fixed | broken |",
            "|---|---|---|---|---|",
        ]
        for kind, b, a in found:
            lines += suite_rows(kind, b, a)
            lines += answer_rows(b, a)
        if note:
            lines += ["", note]
    for title, kinds, label, note in SINGLES:
        found = [(k, runs[(k, label)]) for k in kinds if (k, label) in runs]
        if not found:
            continue
        lines += [
            "",
            f"## {title}",
            "",
            f"`{label}`, {describe(found[0][1]['system'])}.",
            "",
            "| suite | result |",
            "|---|---|",
        ]
        for kind, r in found:
            lines += suite_rows(kind, r, None)
        lines += ["", note]
    table = tn_rows(runs)
    if table:
        lines += ["", "## Text normalizers side by side", ""] + table + ["", TN_NOTE]
    text = "\n".join(lines) + "\n"
    (ROOT / "results/RESULTS.md").write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
