# tr-voice-eval

Measurements for Turkish in open-source voice tools: does the text get read the way a Turkish speaker would say it,
and does the assistant understand the question? Each suite is small, built from text nobody wrote for it where
possible, and comes with the script that rebuilt it.

Results are in [results/RESULTS.md](results/RESULTS.md). In short:

| | before | after |
|---|---|---|
| espeak-ng (Piper's phonemizer), ordinals before a lower-case word | 0 of 6156 | 6154 of 6156 with espeak-ng/espeak-ng#2724 |
| espeak-ng, sentences with numbers read like the checked reference | 144 of 185 | 154 of 185 with #2724 |
| Home Assistant, Turkish time and date questions understood | 0 of 25 | 25 of 25 with OHF-Voice/intents#4378 and the date branch |

## Suites

| suite | what | size | source |
|---|---|---|---|
| `data/numbers` | sentences with digits, spoken references | 200 (185 scored) | Turkish Wikipedia and Wikinews |
| `data/ordinals` | "number, dot, word" in running text | 10,120 | Turkish Wikipedia and Wikinews |
| `data/assistant` | what a home assistant says: time, temperature, money, dates | 30 | written here |
| `data/intents` | questions a Home Assistant user asks, and some it must not take | 30 | OPUS-100 subtitles, native phrasings |

Each `data/*` folder says how it was built. `data/numbers/README.md` explains the references and labels.

## How it scores

- **Phonemizer (`eval/frontend.py`, `eval/ordinals.py`).** espeak-ng is given the written text and each accepted
  spoken form. The sentence passes when the phonemes are equal, ignoring stress, word boundaries and a few
  allophones espeak-ng picks differently in number mode (`iki` is [ici] as a number, [ikɪ] as a word). An ordinal
  counts as read when the number comes out with the [ndZ] of -ıncı/-inci/-uncu/-üncü.
- **Text normalization (`eval/nemo_tn.py`).** Output compared with the accepted spoken forms after lower-casing and
  removing punctuation.
- **Intents (`eval/ha_intents.py`).** Each question parsed with the parser of an OHF-Voice/intents checkout; the
  intent must be the expected one, or none for the negative rows.
- **End to end (`eval/ha/`).** A `home-assistant-intents` package built from a checkout, installed next to Home
  Assistant's own test fixtures, and the conversation agent asked in Turkish with the clock fixed. Runs in Docker.

## Running

```bash
python eval/frontend.py --espeak ~/src/espeak-ng/build --label upstream
python eval/ordinals.py --espeak ~/src/espeak-ng/build --label upstream
python eval/nemo_tn.py --nemo ~/src/NeMo-text-processing --label nemo-tr
python eval/ha_intents.py --intents ~/src/intents --python ~/src/intents/venv/bin/python --label ha-upstream
python eval/report.py
docker run --rm -v ~/src/intents:/intents:ro -v "$PWD/eval/ha":/e2e:ro python:3.14 bash /e2e/run.sh
```

espeak-ng is built from source (`cmake -B build && cmake --build build`); NeMo needs the Turkish grammar from
NVIDIA/NeMo-text-processing#547; the intents parser needs the requirements of OHF-Voice/intents.

## Caveats

- The assistant and intent suites were written by the same people who wrote the NeMo grammar and the Home Assistant
  sentences they test, so a perfect score there says little on its own. The corpus-based rows are the outside check.
- The number references are NeMo's output, checked by hand, so that suite cannot score NeMo.
- Work was done with an AI coding assistant; the Turkish phrasing and every label decision were made by a native
  speaker.

## Related changes

- NVIDIA/NeMo-text-processing#547: Turkish text normalization
- espeak-ng/espeak-ng#2724: Turkish ordinal numbers
- OHF-Voice/intents#4378: Turkish "saat kaç"
