"""num2words (lang=tr) as a line filter, for eval/tn_command.py: the normalizer a developer writes first.

Every number is replaced by num2words' reading of it, written the Turkish way: dots between thousands, a comma
before decimals ("1.250,50" is 1250.50). Nothing else is touched, so a suffix stays as written ("4'e" is "dört'e"),
and dates, times, currencies, units and acronyms are left to the number rule. That is the point of the baseline:
it shows how far the plain number rule gets. num2words writes a Turkish number as one word ("binikiyüzelli");
the scorer also counts the items that pass with spaces ignored.

  python eval/adapters/num2words_lines.py < texts.txt
"""

import re
import sys
from num2words import num2words

NUMBER = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")


def read(match: re.Match) -> str:
    text = match.group(0).replace(".", "").replace(",", ".")
    value = float(text) if "." in text else int(text)  # num2words 0.5.14 reads Decimal("3.45") as ""
    return num2words(value, lang="tr")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin.buffer.read().decode("utf-8").splitlines():
        print(NUMBER.sub(read, line))


if __name__ == "__main__":
    main()
