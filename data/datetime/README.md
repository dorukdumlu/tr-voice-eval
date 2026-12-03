# Date and time suite

98 sentences with a date written in digits ("15.01.2027", "01/06/2027") or a time ("17:00", "saat 14.30", "14.30'da"),
113 dates and times in all, from text nobody wrote for this repository: Turkish Wikipedia (67) and Turkish Wikinews
(31). 43 sentences are drawn for a date and 55 for a time; a sentence can have both. `build/datetime_from_wiki.py`
draws them; the search results change as the wikis do, so this file is the reference copy.

It is held out from the work on reading dates and times in espeak-ng: the rule was written against the banking suite
(`data/banking`) and frozen before this sample was drawn, and is scored here once.

| column | meaning |
|---|---|
| `kind` | what the sentence was drawn for: `date` or `time` |
| `written` | the sentence as written |
| `spans` | the dates and times in it, separated by ` \| `, with their suffix ("10.04'te") |
| `spoken` | the sentence with each date and time replaced by its reading; several readings separated by `\|` |

Only the dates and times differ between `written` and `spoken`, so a system's reading of the rest of the sentence
(a year on its own, an amount) is the same on both sides and does not count.

A date is read with the day as a cardinal and the month by name, without the day's leading zero ("01.07.2012": "bir
temmuz iki bin on iki"). A time on the hour is read without the minutes ("17:00": "on yedi", "04:00'da": "dörtte").
Minutes under ten are read with "sıfır" ("10:09'da": "on sıfır dokuzda"); "onu dokuz geçe" is not accepted.
"00.01'den" is accepted as "sıfır sıfır birden" and "sıfır birden".

Left out: 17 reference lines (a source and its date, or "Erişim tarihi: 12.12.2011") and five "n:nn" that are not
times of day: two song lengths, a Bible verse ("Matta 21:42"), a reference to a passage ("De Officiis 1:22") and a
sentence in English ("5:57 a.m.").

`build/datetime_readings.py` finds the dates and times and reads them. The readings were drafted with the Turkish
NeMo grammar (NVIDIA/NeMo-text-processing#547) and checked by hand. One was wrong ("21.50" read with "virgül") and one
was given a second reading; both are in the script. Two more times read with "virgül" ("saat 22.05", "saat 20.10")
were missed in that check and found when espeak-ng was first scored here, as the two sentences it failed; they are
corrected, and the score before the correction is kept in `results/RESULTS.md`. Since the references start from NeMo's output, NeMo's score here
is not independent.
