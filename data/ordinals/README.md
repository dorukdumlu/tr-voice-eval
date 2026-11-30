# Ordinal corpus

Every "number, dot, word" (`\d{1,4}\. \S+`) in 12,000 Turkish Wikipedia articles (2023-11-01 dump, 120 blocks of
100 rows at seeded offsets) and in all Turkish Wikinews articles: 10,120 cases. `context` is up to 80 characters
on each side. `build/ordinals_from_wiki.py` rebuilds it.

Matching is done on whole paragraphs, not sentences: splitting at ". " followed by a capital first would drop
"1. Dünya Savaşı" and "3. Lig".

| next word | cases | what it is |
|---|---|---|
| lower case | 6,156 | an ordinal in every case checked ("19. yüzyıl", "3. oldu") |
| capitalised | 3,718 | mostly an ordinal ("3. Lig", "9. Ordu"); some are a year ending a sentence |
| other | 246 | digits, brackets, punctuation |

`eval/ordinals.py` scores the lower-case cases and reports the capitalised share.
