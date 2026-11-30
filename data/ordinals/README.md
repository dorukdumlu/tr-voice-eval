# Ordinal corpus

Every "number, dot, word" (`\d{1,4}\. \S+`) in 12,000 Turkish Wikipedia articles (2023-11-01 dump, 120 blocks of
100 rows at seeded offsets) and in all Turkish Wikinews articles: 10,120 cases in `occurrences.tsv`. `context` is
up to 80 characters on each side. `build/ordinals_from_wiki.py` rebuilds it.

Matching is done on whole paragraphs, not sentences: splitting at ". " followed by a capital first would drop
"1. Dünya Savaşı" and "3. Lig".

| next word | cases | what it is |
|---|---|---|
| lower case | 6,156 | an ordinal in every case checked ("19. yüzyıl", "3. oldu") |
| capitalised | 3,718 | mostly an ordinal ("3. Lig", "9. Ordu"); some end a sentence |
| other | 246 | digits, brackets, punctuation |

## Capitalised samples

Two random samples of 300 capitalised cases, each labelled from its context; `line` is the case's line in
`occurrences.tsv` and `note` says why a case is not `ordinal`.

| label | meaning |
|---|---|
| `ordinal` | read as an ordinal: "3. Lig" is "üçüncü lig" |
| `cardinal` | not an ordinal, mostly a year or page number that ends a reference ("Academic Press, 2003. ISBN") |
| `either` | list item numbers, track and chess move numbers, foreign-language text; not scored |

| file | drawn by | ordinal | cardinal | either |
|---|---|---|---|---|
| `capitalised_sample.tsv` | `build/sample_capitalised.py` | 266 | 19 | 15 |
| `capitalised_test.tsv` | `build/sample_capitalised_test.py` | 272 | 19 | 9 |

A rule for capitalised cases was written against the first sample only. The second was drawn and labelled before the
rule was run on it, and is reported as measured. It shares no case with the first, takes every remaining Wikinews
case (121; news is closer to what an assistant reads) and 179 from Wikipedia.

One annotator labelled both samples; a native speaker checked every `cardinal` and `either` row and the unclear
`ordinal` ones.

## Scoring

`eval/ordinals.py` scores the lower-case cases by occurrence, each read on its own ("3. kat"), and the samples by
label: an ordinal must be read as one, a cardinal must not. Sample cases are read with up to 40 characters of the
text before them, because whether "2003. ISBN" ends a sentence depends on that text ("Press, 2003." or
"5080-5084.").
