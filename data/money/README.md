# Money suite

76 sentences with an amount of money (108 amounts) from text nobody wrote for this repository: Turkish Wikipedia
(67) and Turkish Wikinews (9), found by searching for a digit before "TL", "lira" or "kuruş", or "₺".
`build/money_from_wiki.py` draws them; the search results change as the wikis do, so this file is the reference copy.

It is held out from the work on reading amounts in espeak-ng: a rule is written against the banking suite
(`data/banking`) and scored here once.

| column | meaning |
|---|---|
| `written` | the sentence as written |
| `amounts` | the amounts in it, separated by `\|`, with their suffix ("162 TL'den", "₺130'lık") |
| `spoken` | the sentence with each amount replaced by its reading; several readings separated by `\|` |

Only the amounts differ between `written` and `spoken`, so a system's reading of the rest of the sentence (a date,
a year) is the same on both sides and does not count.

`TL` and `₺` are read "lira" or "Türk lirası" ("liraya", "Türk lirasına"); with kuruş after it only "lira" ("bir lira
kırk beş kuruş"). A decimal before "milyon" or "milyar" is read with "virgül" ("₺10,7 milyon": "on virgül yedi milyon
lira"). A decimal written before the word "lira" or "kuruş" is accepted with "virgül" too ("918,24 lira": "dokuz
yüz on sekiz lira yirmi dört kuruş" or "dokuz yüz on sekiz virgül yirmi dört lira").

Left out: a citation line, a heading, two cut-off sentences, an Ottoman coin name ("6'lık"), an asteroid designation
("1924 TL"), an amount garbled in the source ("₺3 milyon 963 lira"), a suffix written as its own word ("110TL den")
and a sentence with YTL, which is no longer said.

`build/money_readings.py` finds the amounts and reads them. The readings were drafted with the Turkish NeMo grammar
(NVIDIA/NeMo-text-processing#547) and checked by hand. Six were wrong and were corrected, all amounts in "₺" with
"milyon" or "milyar" ("₺10,7 milyon" came out "on lira yetmiş kuruş milyon"). Since the references start from NeMo's
output, NeMo's score here is not independent.
