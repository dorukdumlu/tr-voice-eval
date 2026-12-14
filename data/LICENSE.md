# Data licences

| path | source | licence |
|---|---|---|
| `numbers/sentences.tsv`, rows with `source = wikipedia` | Turkish Wikipedia | CC BY-SA 3.0 (as listed for `wikimedia/wikipedia`), attribution to Wikipedia contributors; the article title is in `title` |
| `numbers/sentences.tsv`, rows with `source = wikinews` | Turkish Wikinews | CC BY 2.5, attribution to Wikinews contributors; article title and revision in `title` |
| `numbers/sentences.tsv`, column `spoken` | output of the NeMo Turkish grammar, checked by hand | CC BY-SA 3.0 |
| `ordinals/occurrences.tsv` | Turkish Wikipedia and Wikinews, as above | CC BY-SA 3.0 |
| `ordinals/capitalised_sample.tsv`, `ordinals/capitalised_test.tsv` | rows of `occurrences.tsv`, labels added here | CC BY-SA 3.0 |
| `responses/ha_tr.tsv` | written for this repository | CC BY 4.0 |
| `suffixes/cases.tsv`, `suffixes/check_sample.tsv` | forms taken from the Turkish Wikipedia and Wikinews texts above, readings and labels added here | CC BY-SA 3.0 |
| `assistant/formats.tsv` | written for this repository | CC BY 4.0 |
| `banking/formats.tsv` | written for this repository | CC BY 4.0 |
| `money/sentences.tsv` | Turkish Wikipedia (CC BY-SA 4.0) and Turkish Wikinews (CC BY 2.5) sentences; readings added here | as the source of each sentence |
| `datetime/sentences.tsv` | Turkish Wikipedia (CC BY-SA 4.0) and Turkish Wikinews (CC BY 2.5) sentences; readings added here | as the source of each sentence |
| `audio/listening.tsv` | texts from the suites above, listening results added here | as the suite each text comes from; results CC BY 4.0 |
| `number-words/sample_labelled.tsv`, `labels_second.tsv`, `itn_*.txt` | Common Voice Turkish sentences (CC0 1.0); labels and grammar output added here | CC0 for the sentences, labels CC BY 4.0 |
| `intents/ha_tr.tsv` | written for this repository; forms marked `corpus` were checked against OPUS-100 en-tr | CC BY 4.0 |

OPUS-100 text is not included. `build/opus_*_questions.py` count question forms in it; download the corpus from
Hugging Face (`Helsinki-NLP/opus-100`, config `en-tr`) to rerun them.

`results/answers/` holds answers recorded from Home Assistant, which builds them from the response templates of
OHF-Voice/intents (CC BY 4.0).

The code is under the Apache License 2.0 (`LICENSE`).
