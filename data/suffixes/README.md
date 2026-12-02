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
was ported from. A native speaker checked a sample of them; see below.

`eval/frontend.py` scores two things for each case: the sounds ("dördü", not "dörtü") and whether the suffix is part
of the number's last word rather than a word of its own ("dörde", not "dört e"). Stress is not scored here.

## Checked sample

`check_sample.tsv` has 52 cases of `cases.tsv`, drawn by `build/sample_suffix_check.py`, and 6 forms the texts do
not have but a reader meets ("10'larca", "2'yle"; `case` is `constructed`). Cases whose stress does not follow the
default rule (-ki, the copula -DIr and -(y)DI, the clitic -(y)lA) are all taken, up to a cap; the others are drawn
at random. The sheet is shuffled and shows no system output.

| column | meaning |
|---|---|
| `reading_ok` | `e` if `spoken` is right; otherwise `note` has the right reading |
| `stress` | the last word with the stressed syllable in capitals: "dokuzDAki", "DÖRTtür", "iKİYle" |

A native speaker found all 58 readings right. The stress column was drafted from the stress rule and then
confirmed by the same speaker, so it is not an independent labelling.

`eval/suffix_check.py` scores the sample: the sounds, the suffix joined to the number, and the stress, counted
from the end of the word because espeak-ng joins some number words into one.
