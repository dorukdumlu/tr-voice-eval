# Number words that are not numbers

How often a word that a Turkish inverse text normalizer could read as a number of 10 or more is not a number, and
what the Turkish ITN grammar does with each case.

## Corpus

The Turkish sentences that Common Voice volunteers read aloud: `server/data/tr/wiki.tr.txt`,
`sentence-collector.txt` and `setimes.txt` in `common-voice/common-voice` at the commit in `COMMIT`, 401,351 lines.
Digits are not allowed in them, so every number is written in words. The files are not copied here; download them
at that commit to rerun.

`build/number_words_count.py` finds every token that the grammar could read as a number of 10 or more: "on",
"yirmi" to "doksan", "yüz", "bin", "milyon", "milyar", bare or with a suffix chain the grammar accepts. There are
33,098. Numbers below ten are left out.

## Sample and labels

`sample_labelled.tsv`: 440 of the 33,098, drawn by `build/number_words_sample.py` (seed 20261213), 20 to 40 per
bucket. `line` is the 0-based line in `source`.

| label | meaning |
|---|---|
| `N` | a number, and digits keep the meaning ("yüz metre") |
| `I` | a number that Turkish keeps in words: names, proverbs, "binde üç", "birkaç bin" |
| `W` | not a number: the pronoun "o" ("onu", "ona"), "yüz" (*face*), "yüzünden", the verb "binmek", the patronym "bin" |

The labels were drafted with an AI assistant. `labels_second.tsv` is a second labelling by a different model that
saw only the token and its sentence; it agreed on 432 of 440 (Cohen's kappa 0.95). Five labels in
`sample_labelled.tsv` were changed after the comparison; their `note` says why. I then checked by hand the 8
differences, the 9 rows the second labeller marked as unsure and 20 random rows where both agreed, and changed none.

## Grammar runs

The grammar is the Turkish ITN on branch `tr-itn` of `dorukdumlu/NeMo-text-processing`, commit `831d9d42`.

| file | what |
|---|---|
| `itn_in.txt` | the 440 sentences, lower-cased and without punctuation |
| `itn_out.txt` | `build/number_words_itn.sh itn_in.txt --rebuild`: input, lower-cased output, cased output |
| `itn_out_base.txt` | `build/number_words_itn_no_rules.sh <this repo>`: the same grammar with the homograph rules removed by `build/number_words_no_rules.py` |
| `judge.txt`, `judge_base.txt` | `build/number_words_judge.py [itn_out_base.txt]`: per label, how many tokens became digits, and every case where that disagrees with the label |
| `roundtrip.txt` | `build/number_words_roundtrip.py`: outputs with digits read back with the Turkish TN grammar; it shows split or wrong values, not words that should have stayed words |
| `stats.txt` | `build/number_words_stats.py`: share not a number per bucket (Wilson 95%), weighted by bucket size (stratified Jeffreys interval) |
| `time_probe.txt`, `time_probe_out.txt` | ten clock-time and pronoun sentences written for this suite, and the grammar's output; examples, not a sample |

| label | sampled | digits, no rules | digits, with rules |
|---|---|---|---|
| `W` | 78 | 78 | 1 |
| `I` | 22 | 18 | 8 |
| `N` | 340 | 319 | 303 |

## Rerun

Run the Python scripts from this folder with the NeMo branch on `PYTHONPATH`:

```
python ../../build/number_words_count.py <common voice data/tr folder> candidates.json
python ../../build/number_words_sample.py <common voice data/tr folder> candidates.json sample.tsv
python ../../build/number_words_stats.py
python ../../build/number_words_judge.py
python ../../build/number_words_judge.py itn_out_base.txt
python ../../build/number_words_roundtrip.py .
```

The shell scripts take `NEMO` (the NeMo checkout, default
`~/src/NeMo-tr-itn`) and `VENV` (a virtualenv with pynini) from the environment.
