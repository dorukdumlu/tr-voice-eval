# Suffix suite

Every "<number>'<suffix>" in the texts of this repository (the contexts of `data/ordinals` and the sentences of
`data/numbers`): 384 different forms, 894 occurrences, and 5 more with thousands dots ("16.000'den").
`build/suffixes_from_corpus.py` rebuilds it.

| column | meaning |
|---|---|
| `written` | the number and suffix as written ("4'ü", "1844'de", "1990'larda") |
| `spoken` | how it is said: the number in words, the suffix rebuilt for the last word ("dördü", "bin sekiz yüz kırk dörtte") |
| `split` | `dev` and `test`, half each by a fixed seed; `thousands` for the dot-grouped numbers, added later |
| `count` | occurrences in the texts |

Left out: numbers with three decimals ("66,135'tir", mostly an English thousands separator in Wikipedia) and the
minutes of a time ("09:00'da", "17.30'da"), which are read as a time.

The writer chooses a suffix for what they have in mind and sometimes misspells it, so `spoken` is not always the
suffix as written: "1844'de" is "kırk dörtte", "550.000'ya" is "beş yüz elli bine". The readings are built with the
inflection module of the Turkish NeMo grammar (NVIDIA/NeMo-text-processing#547), the same rules the espeak-ng change
was ported from; a native speaker checked a sample of them.

`eval/frontend.py` scores two things for each case: the sounds ("dördü", not "dörtü") and whether the suffix is part
of the number's last word rather than a word of its own ("dörde", not "dört e"). Stress is not scored.
