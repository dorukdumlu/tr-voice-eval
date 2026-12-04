"""Does a spoken form say the same numbers as the written text? A check on a normalizer's output, not a normalizer.

A voice agent that lets a model write out numbers can check each answer before it is spoken: read the numbers back
out of the spoken form and compare them with the digits in the source. If they differ, the sentence falls back to a
rule reading. This module is that check.

Both texts become a string of values in the order they are said: every number (in digits or in words, "dört yüz",
"dördüncü", "yirmi yedide"), a month name as its number, "virgül" and the decimal comma as ",", "buçuk" as ",5",
"yüzde" and "%" as "%", "eksi" before a number as "-", lira (TL, ₺) as "L" and kuruş as "K". Other words are ignored.
The spoken form agrees when its string is one of the readings the written text allows:

- a leading zero may be left out ("05.02.2027" as "beş şubat"), and a group of zeros entirely ("17:00" as "on yedi",
  "0,75 TL" as "yetmiş beş kuruş");
- ":30" may be "buçuk"; a day-month date may be read month first when both are 12 or less;
- "1.250,50 TL" may be "bin iki yüz elli lira elli kuruş" or "bin iki yüz elli virgül elli lira";
- "2,5 milyon" may be "iki buçuk milyon" or "iki milyon beş yüz bin", "2 bin 240" "iki bin iki yüz kırk".

Digit strings are compared as a whole, so a telephone number may be grouped in any way ("sıfır sekiz yüz elli" or
"sıfır sekiz beş sıfır"). It checks values, not wording: "bir bin beş yüz" agrees with "1.500", "kurus" is not
"kuruş", and acronyms, Roman numerals and English number words are not read.
"""

import re
from decimal import Decimal, InvalidOperation

UNITS = {"sıfır": 0, "bir": 1, "iki": 2, "üç": 3, "dört": 4, "dörd": 4, "beş": 5, "altı": 6, "yedi": 7}
UNITS |= {"sekiz": 8, "dokuz": 9}
TENS = {"on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80}
TENS |= {"doksan": 90}
SCALES = {"bin": 10**3, "milyon": 10**6, "milyar": 10**9, "trilyon": 10**12}
MONTHS = {"ocak": 1, "ocağ": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6, "temmuz": 7}
MONTHS |= {"ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12, "aralığ": 12}
MARKS = {"yüzde": "%", "virgül": ",", "buçuk": ",5", "buçuğ": ",5", "lira": "L", "tl": "L", "try": "L"}
MARKS |= {"kuruş": "K"}

# what may follow a number word: case, possessive, plural, ordinal, copula ("dörde", "yirmi yedide", "dördüncü",
# "onuncusu", "doksanlarda", "beştir", "yüzlük")
SUFFIX = re.compile(
    r"(?:[ıiuü]?nc[ıiuü])?"
    r"(?:[ıiuü]|y[ıiuü]|s[ıiuü]|n?[ıiuü]n|y?[ae]|n[ae]|n[ıiuü]|n?[dt][ae]n?|[dt][ae]ki|l[ıiuü]k|l[ıiuü]|l[ae]r|y?l[ae]"
    r"|[dt][ıiuü]r|y?[ıiuü]m)*"
)
STEMS = sorted(
    [(w, "unit" if v < 10 else "ten", v) for w, v in (UNITS | TENS).items()]
    + [("yüz", "hundred", 100)]
    + [(w, "scale", v) for w, v in SCALES.items()]
    + [(w, "month", v) for w, v in MONTHS.items()]
    + [(w, "mark", v) for w, v in MARKS.items()],
    key=lambda s: -len(s[0]),
)
TOKEN = re.compile(r"\d+(?:[.,:/]\d+)*|[^\W\d_]+|\S")
THOUSANDS = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?")


def lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def word(w: str):
    """(kind, value, suffixed) for a number word, a month or a marked word; None for any other word."""
    w = lower(w)
    for stem, kind, value in STEMS:
        if w.startswith(stem) and SUFFIX.fullmatch(w[len(stem) :]):
            return kind, value, w != stem
    return None


def tokens(text: str) -> list[tuple[str, str]]:
    """("num", "1.250,50"), ("word", "lira"), ("sym", "%"); a ₺ before an amount is moved after it, where it is said."""
    items, spans = [], []
    for m in TOKEN.finditer(text):
        t = m.group()
        kind = "num" if t[0].isdigit() else "word" if t[0].isalpha() or t[0] == "_" else "sym"
        items.append((kind, t))
        spans.append(m.span())
    out, i = [], 0
    while i < len(items):
        kind, t = items[i]
        if t in "-−" and kind == "sym":
            start, end = spans[i]
            # a minus sign stands apart from what is before it and on the number after it: "Dışarısı -3",
            # not a range "18-24" or "2008 - 2009", or "COVID-19"
            attached = i + 1 < len(items) and items[i + 1][0] == "num" and spans[i + 1][0] == end
            apart = start == 0 or text[start - 1].isspace() or text[start - 1] in "(["
            if attached and apart and (not out or out[-1][0] != "num"):
                out.append(("sym", "-"))
            i += 1
            continue
        if t == "₺" and i + 1 < len(items) and items[i + 1][0] == "num":
            j = i + 2
            while j < len(items) and items[j][0] == "word" and (word(items[j][1]) or ("",))[0] == "scale":
                j += 1
            out.extend(items[i + 1 : j])
            out.append(("sym", "₺"))
            i = j
            continue
        out.append(items[i])
        i += 1
    return out


class Words:
    """Reads number words into values: "bin dokuz yüz yetmiş beş" is 1975, "on on beş" is 10 and 15."""

    def __init__(self, emit):
        self.emit = emit
        self.open = False
        self.total = self.block = 0
        self.last_kind = self.last_value = None
        self.last_scale = None
        self.fraction = False  # the number after "virgül": "iki virgül beş milyon" is 2,5 and a million

    def close(self):
        if self.open:
            self.emit(str(self.total + self.block))
            self.fraction = False
        self.open = False
        self.total = self.block = 0
        self.last_kind = self.last_value = self.last_scale = None

    def start(self):
        self.close()
        self.open = True

    def feed(self, kind: str, value: int, suffixed: bool):
        if kind == "unit" and value == 0:
            self.close()
            self.emit("0")
            return
        if kind == "unit":
            if not self.open or self.block % 10 or self.last_kind == "unit":
                self.start()
            self.block += value
        elif kind == "ten":
            if not self.open or self.block % 100:
                self.start()
            self.block += value
        elif kind == "hundred":
            if self.open and self.block >= 10 and self.last_kind == "unit":
                # "doksan iki yüz" is 90 and 200, not 92 and 100
                unit = self.last_value
                self.block -= unit
                self.close()
                self.open, self.block = True, unit * 100
            elif self.open and self.block < 10:
                self.block = (self.block or 1) * 100
            else:
                self.start()
                self.block = 100
        elif kind == "scale":
            if not self.open or self.fraction or (self.last_scale is not None and value >= self.last_scale):
                self.start()
            self.total += (self.block or 1) * value
            self.block = 0
            self.last_scale = value
        self.last_kind, self.last_value = kind, value
        if suffixed:
            self.close()


def number(t: str):
    """The value of a written amount ("1.250,50", "2,5", "15"), or None for a date, time or other token."""
    if THOUSANDS.fullmatch(t):
        t = t.replace(".", "")
    elif re.search(r"[.:/]", t) or t.count(",") > 1:
        return None
    try:
        return Decimal(t.replace(",", "."))
    except InvalidOperation:
        return None


def canonical(t: str) -> str:
    """A token in digits as the value string, every digit kept: "1.250,50" is "1250,50", "05.02.2027" "05022027"."""
    if THOUSANDS.fullmatch(t):
        return t.replace(".", "")
    return re.sub(r"[.:/]", "", t)


def readings(t: str) -> str:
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
                parts.append(sep or ("," if seps[k - 1] == "," else ""))
            parts.append("(?:" + "|".join(re.escape(a) for a in sorted(alts[i], key=len, reverse=True)) + ")")
        out.append("".join(parts))
    return "(?:" + "|".join(out) + ")"


def walk(items: list[tuple[str, str]], spoken: bool, combos: bool = True) -> str:
    """The value string of a spoken form, or the regular expression of a written text's readings."""
    out: list[str] = []
    emit = out.append if spoken else (lambda s: out.append(re.escape(s)))
    words = Words(emit)
    i = 0
    while i < len(items):
        kind, t = items[i]
        if kind == "num":
            words.close()
            if spoken:
                out.append(canonical(t))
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
    return "".join(out)


def is_lira(item) -> bool:
    if item[0] == "sym":
        return item[1] == "₺"
    info = word(item[1]) if item[0] == "word" else None
    return info is not None and info[0] == "mark" and info[1] == "L"


def written_amount(items, i, out, combos: bool = True) -> int:
    """Readings of the number at items[i], with the scale words and the lira after it; returns the next index."""
    t = items[i][1]
    value = number(t)
    # "2,5 milyon", "3 milyar 755 milyon", "2 bin 240": also said as one number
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
            alts = [normal + "L", re.escape(f"{whole}L" if not digits else f"{whole},{digits}L")]
            if digits:
                alts.append(re.escape(f"{whole}L{int(digits.ljust(2, chr(48))[:2])}K"))
            k += 1
        else:
            alts = [normal] + ([re.escape(str(whole))] if not digits else [])
        out.append("(?:" + "|".join(alts) + ")")
        return k
    base = readings(t)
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
    """Does the spoken form say the numbers of the written text?"""
    return re.fullmatch(pattern(written), values(spoken)) is not None
