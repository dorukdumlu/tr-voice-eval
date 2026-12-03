# tr-voice-eval

Measurements for Turkish in open-source voice tools. Does the text get read the way a Turkish speaker would say it?
Does the assistant understand the question, and is its answer right? Each suite says where its items come from,
the rows are in the repository, and the numbers in [results/RESULTS.md](results/RESULTS.md) are regenerated from
pinned commits.

## Results

Shares with a 95% interval; *fixed* and *broken* count the same items in the two runs.

| | before | after | fixed / broken |
|---|---|---|---|
| espeak-ng (Piper's phonemizer): ordinals before a lower-case word, 6,156 occurrences | 0% | 99.9% with espeak-ng/espeak-ng#2724 | 6154 / 0 |
| espeak-ng: sentences with numbers, read like the checked reference | 150 of 185 (81.1%, 74.8–86.1) | 160 of 185 (86.5%, 80.8–90.7) | 10 / 0 |
| espeak-ng: ordinals before a capitalised word, labelled sample | 0 of 266 | 0 of 266 | open |
| Home Assistant: Turkish time and date questions understood | 0 of 25 | 25 of 25 with OHF-Voice/intents#4378 and a date branch | 25 / 0 |
| Home Assistant: answers right, with realistic devices | 5 of 10 | 8 of 10 with OHF-Voice/intents#4383 | 3 / 0 |

## What the suites found

**Home Assistant reads out the thermostat mode instead of the temperature.** Asked "Sıcaklık kaç derece?" by a
voice satellite in a room with a heating thermostat at 21.5, Home Assistant 2026.10.4 answers "heat derece". The
Turkish template reads the entity state, which for a thermostat is its mode (`heat`, `cool`, `off`); the English
and German templates read `current_temperature`. The repository's Turkish test hides it by giving the thermostat
the state "21". A fix has to write the decimal with a comma, as the German template does: espeak-ng reads "21.5"
as "yirmi bir nokta beş". OHF-Voice/intents#4383 fixes it.

**Some error answers say the English name of a device type**: "Salon bir curtain içermiyor.", "Salon bir light
içermiyor." The success answers do not have this problem, although the repository's tests suggest they do
("curtain kapatıldı"): in Home Assistant the answer uses the words the user said ("perdeler kapatıldı").

**Ordinals before a capitalised word are not read at all** ("3. Lig", "9. Ordu", "2. Dünya Savaşı"), with or
without #2724: espeak-ng ends the clause at the dot. They are 37% of the "number, dot, word" cases in the corpus.
A rule that reads all of them as ordinals is not the fix either: in a random sample of 300, 19 are not ordinals,
mostly a year or page number that ends a reference ("Academic Press, 2003. ISBN"), once a German-style date
("27. Aralık 1912").

**espeak-ng drops the minus sign**: "Dışarısı -3 °C." is read "dışarısı üç derece ce". The assistant suite also
shows "°C" read as "derece ce", "TL" as letters, "09:00" as "dokuz sıfır sıfır", "17.30" and "14.03.2026" with
"nokta", and "18-24" without "ile".

## Suites

| suite | what | size | source |
|---|---|---|---|
| `data/numbers` | sentences with digits, spoken references | 200 (185 scored) | Turkish Wikipedia and Wikinews |
| `data/ordinals` | "number, dot, word" in running text | 10,120, and a labelled sample of 300 capitalised cases | Turkish Wikipedia and Wikinews |
| `data/assistant` | what a home assistant says: time, temperature, money, dates | 31 | written here |
| `data/banking` | what a bank's or insurer's voice agent says: amounts, rates, dates, IBAN, phone numbers, acronyms | 102 | written here |
| `data/money` | sentences with an amount of money, held out from the work on amounts | 76 | Turkish Wikipedia and Wikinews |
| `data/datetime` | sentences with a date or time in digits, held out from the work on dates and times | 98 | Turkish Wikipedia and Wikinews |
| `data/intents` | questions a Home Assistant user asks, and some it must not take | 30 | OPUS-100 subtitles, native phrasings |
| `data/responses` | what Home Assistant answers, with realistic devices | 10 | written here, answers recorded in Home Assistant |
| `data/suffixes` | "<number>'<suffix>" forms, and a sample with the reading and stress checked | 389, sample 58 | Turkish Wikipedia and Wikinews |
| `data/audio` | the same text through Piper with two espeak-ng builds, compared by ear | 37 pairs | the suites above |

Each `data/*` folder has a README on how it was built.

## How it scores

- **Phonemizer (`eval/frontend.py`, `eval/ordinals.py`).** espeak-ng is given the written text and each accepted
  spoken form. The sentence passes when the phonemes are equal, ignoring stress, word boundaries and a few
  allophones espeak-ng picks differently in number mode (`iki` is [ici] as a number, [ikɪ] as a word). An ordinal
  counts as read when the number comes out with the [ndZ] of -ıncı/-inci/-uncu/-üncü. In the capitalised sample
  the cases that are not ordinals must come out without it. A number with a suffix ("4'ü") must come out as one
  word with the suffix rebuilt ("dördü"); in the checked sample the stressed syllable must match the label too
  (`eval/suffix_check.py`).
- **Listening (`eval/audio/`).** espeak-ng's phonemes for a text, made the way Piper makes them, are spoken by
  Piper's Turkish voice; the two builds' audio is compared by ear, A and B unlabelled. A speech recogniser was
  tried and does not work as a judge here; `data/audio/README.md` says why.
- **Text normalization (`eval/nemo_tn.py`, `eval/tn_command.py`).** Output compared with the accepted spoken forms
  after lower-casing and removing punctuation. `eval/tn_command.py` scores any normalizer that runs as a command,
  one text per line in and one per line out, on the number, assistant, banking, money and date/time suites:

  ```bash
  python eval/tn_command.py --label my-tn --name "My normalizer 1.2" -- ./normalize --lang tr
  ```

  `eval/adapters/nemo_lines.py` wraps NeMo this way and gives the same result as `eval/nemo_tn.py`.
- **Intents (`eval/ha_intents.py`).** Each question parsed with the parser of an OHF-Voice/intents checkout; the
  intent must be the expected one, or none for the negative rows.
- **Answers (`eval/ha/test_tr_responses.py`, `eval/ha_responses.py`).** Home Assistant runs with its own test
  fixtures in Docker; a voice satellite, a thermostat and covers are registered in one room, the question goes
  through the conversation agent and the answer is compared with the accepted ones.

Every run records the commit of the system it measured and a hash of the suite files (`results/runs/*.json`), with
the failing items. `eval/report.py` refuses to compare two runs made on different data.

## Reproducing

```bash
scripts/run_all.sh
```

builds espeak-ng at the pinned commits (`scripts/build_espeak.sh`), reruns its evals and rewrites
`results/RESULTS.md`. CI does the same on every push and fails if the file changes. NeMo and Home Assistant need
checkouts, passed as environment variables; see the top of `scripts/run_all.sh`. The Home Assistant end-to-end run
needs Docker:

```bash
docker run --rm -v ~/src/intents:/intents:ro -v "$PWD/eval/ha":/e2e:ro python:3.14 bash /e2e/run.sh
```

`pytest tests` checks the scoring functions and the shape of every suite file.

## Caveats

- The assistant, intent and response suites were written by the same people who wrote the NeMo grammar and the
  Home Assistant sentences they test, so a perfect score there says little on its own. The corpus suites are the
  outside check.
- The number references are NeMo's output, checked by hand, so that suite cannot score NeMo.
- The capitalised sample was labelled by one annotator; 15 cases that can be read either way (list markers, track
  and chess move numbers) are not scored.
- The Home Assistant "after" run uses #4378 merged with a date branch that is not public yet.
- Work was done with an AI coding assistant; the Turkish phrasing and every label decision were made by a native
  speaker.

## Related changes

- NVIDIA/NeMo-text-processing#547: Turkish text normalization
- espeak-ng/espeak-ng#2724: Turkish ordinal numbers
- OHF-Voice/intents#4378: Turkish "saat kaç"
- OHF-Voice/intents#4383: Turkish thermostat answer
