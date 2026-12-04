"""Value check, version 2. The same check as `value_check.py` (version 1, kept as it was frozen), with one change: an
amount must be said as one number.

Version 1 compares digit strings whole, so that a telephone number may be grouped in any way. The cost: "üç iki yüz
elli" (3 and 250) agrees with "3.250", because "3" and "250" written side by side are "3250". Version 2 keeps where
one spoken number ends and the next begins, and lets a written number be split into several spoken ones only where
it may be a code: a plain digit string with no lira, kuruş, percent sign or scale word next to it ("0532 123 45 67",
"Dahili 1234", "sonu 4521 ile biten kart", "34 ABC 123"), or a part of a date or time with a leading zero.

An amount must be one spoken number: "3.250", "1.250,50", "250 TL", "%15", "3 bin". The parts of a date or a time
("05.02.2027", "10:15") are numbers of their own, as before. What it still lets through: a plain digit string with no
amount marker next to it, said with a scale word left out ("2027 yılı" as "iki yirmi yedi"), since a code may be read
that way.
"""

import re

from value_check import THOUSANDS, Words, canonical, is_lira, lower, number, tokens, word

BREAK = "_"  # between two numbers said one after the other
GAP = "_?"


def split(alt: str, code: bool) -> str:
    """A digit string as a regular expression; a code may be split anywhere."""
    if not code:
        return re.escape(alt)
    return GAP.join(re.escape(c) for c in alt)


def readings(t: str, code: bool) -> str:
    """A regular expression for the ways a token in digits may be said."""
    if THOUSANDS.fullmatch(t):
        whole, _, frac = t.replace(".", "").partition(",")
        return re.escape(whole) + ("," + re.escape(frac) if frac else "")
    groups, seps = re.split(r"[.,:/]", t), re.findall(r"[.,:/]", t)
    alts = []
    for g in groups:
        a = {g, str(int(g))}
        if int(g) == 0:
            a.add("")
        alts.append(a)
    time = len(groups) == 2 and seps[0] in ".:" and len(groups[1]) == 2 and int(groups[0]) <= 24
    if time and int(groups[1]) < 60 and groups[1] == "30":
        alts[1].add(",5")
    orders = [list(range(len(groups)))]
    date = len(groups) == 3 and seps[0] == seps[1] and seps[0] in "./"
    if date and int(groups[0]) <= 12 and int(groups[1]) <= 12 and int(groups[0]) > 0:
        orders.append([1, 0, 2])
    if len(groups) == 2 and seps[0] == ".":
        seps.append(",")  # "9.6" may be a decimal, "dokuz virgül altı"
        orders.append([0, 1, -1])
    out = []
    for order in orders:
        if order[-1] == -1:
            order, sep = order[:-1], ","
        else:
            sep = None
        parts = []
        for k, i in enumerate(order):
            if k:
                parts.append(sep or ("," if seps[k - 1] == "," else GAP))
            g = groups[i]
            group_code = code or (len(g) > 1 and g.startswith("0"))
            ordered = sorted(alts[i], key=len, reverse=True)
            parts.append(
                "(?:" + "|".join(split(a, group_code) if a[:1].isdigit() else re.escape(a) for a in ordered) + ")"
            )
        out.append("".join(parts))
    return "(?:" + "|".join(out) + ")"


def is_code(items, i) -> bool:
    """Is the number at items[i] a code, which may be said in groups of any size?"""
    t = items[i][1]
    if re.search(r"[.,:/]", t):
        return False  # "3.250", "1.250,50", a date or a time: its parts are handled by readings()
    prev = items[i - 1] if i > 0 else None
    if prev is not None and prev[0] == "sym" and prev[1] in "%₺":
        return False
    nxt = items[i + 1] if i + 1 < len(items) else None
    if nxt is not None:
        if nxt[0] == "sym" and nxt[1] in "%₺":
            return False
        info = word(nxt[1]) if nxt[0] == "word" else None
        if info and info[0] in ("scale", "mark"):
            return False  # "250 TL", "3 bin", "15 kuruş"
    return True


class Spoken:
    """Collects the values of a spoken form, with a break between two numbers said one after the other."""

    def __init__(self):
        self.parts: list[str] = []

    def __call__(self, s: str):
        if self.parts and self.parts[-1][-1:].isdigit() and s[:1].isdigit():
            self.parts.append(BREAK)
        self.parts.append(s)

    def text(self) -> str:
        return "".join(self.parts)


def walk(items, spoken: bool, combos: bool = True) -> str:
    """The value string of a spoken form, or the regular expression of a written text's readings."""
    if spoken:
        collect = Spoken()
        emit = collect
    else:
        out: list[str] = []
        emit = lambda s: out.append(re.escape(s))  # noqa: E731
    words = Words(emit)
    i = 0
    while i < len(items):
        kind, t = items[i]
        if kind == "num":
            words.close()
            if spoken:
                emit(canonical(t))
                i += 1
                continue
            i = written_amount(items, i, out, combos)
            continue
        info = word(t) if kind == "word" else None
        if info is None:
            words.close()
            if kind == "sym" and t in "%-₺":
                emit({"%": "%", "-": "-", "₺": "L"}[t])
            elif kind == "word" and lower(t) == "eksi" and i + 1 < len(items):
                emit("-")
            i += 1
            continue
        wkind, value, suffixed = info
        if wkind in ("month", "mark"):
            words.close()
            emit(str(value))
            words.fraction = value == ","
        else:
            words.feed(wkind, value, suffixed)
        i += 1
    words.close()
    return collect.text() if spoken else GAP.join(out)


def written_amount(items, i, out, combos: bool = True) -> int:
    """Readings of the number at items[i], with the scale words and the lira after it; returns the next index."""
    from decimal import Decimal

    t = items[i][1]
    value = number(t)
    k, total, last, scaled = i + 1, Decimal(0), None, False
    v = value
    while combos and v is not None and k < len(items) and items[k][0] == "word":
        info = word(items[k][1])
        if not info or info[0] != "scale" or (last is not None and info[1] >= last):
            break
        total += v * info[1]
        last, scaled, k = info[1], True, k + 1
        v = None
        if k < len(items) and items[k][0] == "num":
            nxt = number(items[k][1])
            follows = (
                k + 1 < len(items) and items[k + 1][0] == "word" and (word(items[k + 1][1]) or ("",))[0] == "scale"
            )
            if nxt is not None and follows:
                v, k = nxt, k + 1
            elif nxt is not None and nxt < last:
                total += nxt
                k += 1
                break
    if scaled:
        normal, whole = walk(items[i:k], spoken=False, combos=False), int(total)
        digits = str(total).partition(".")[2].rstrip("0")
        if k < len(items) and is_lira(items[k]):
            alts = [normal + GAP + "L", re.escape(f"{whole}L" if not digits else f"{whole},{digits}L")]
            if digits:
                alts.append(re.escape(f"{whole}L{int(digits.ljust(2, chr(48))[:2])}K"))
            k += 1
        else:
            alts = [normal] + ([re.escape(str(whole))] if not digits else [])
        out.append("(?:" + "|".join(alts) + ")")
        return k
    base = readings(t, is_code(items, i))
    if value is not None and "," in t and i + 1 < len(items) and is_lira(items[i + 1]):
        whole, _, frac = canonical(t).partition(",")
        kurus = str(int(frac.ljust(2, "0")[:2]))
        alts = [base + "L", re.escape(str(int(whole))) + "L" + re.escape(kurus) + "K"]
        if int(whole) == 0:
            alts.append(re.escape(kurus) + "K")
        if int(kurus) == 0:
            alts.append(re.escape(str(int(whole))) + "L")
        out.append("(?:" + "|".join(alts) + ")")
        return i + 2
    out.append(base)
    return i + 1


def values(spoken: str) -> str:
    return walk(tokens(spoken), spoken=True)


def pattern(written: str) -> str:
    return walk(tokens(written), spoken=False)


def agrees(written: str, spoken: str) -> bool:
    """Does the spoken form say the numbers of the written text, each amount as one number?"""
    return re.fullmatch(pattern(written), values(spoken)) is not None
