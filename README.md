# tr-voice-eval

Write-ups: [one dot, three bugs](https://dorukdumlu.com/blog/one-dot-three-bugs/) · ["onu" is not 10](https://dorukdumlu.com/blog/turkish-number-words/)

Measurements for Turkish in open-source voice tools. Does the text get read the way a Turkish speaker would say it?
Does the assistant understand the question, and is its answer right? Each suite says where its items come from,
the rows are in the repository, and the numbers in [results/RESULTS.md](results/RESULTS.md) are regenerated from
pinned commits.

## Results

Shares with a 95% interval; *fixed* and *broken* count the same items in the two runs.

| | before | after | fixed / broken |
|---|---|---|---|
| espeak-ng (Piper's phonemizer): a number with a dot before a lower-case word, 6,154 occurrences: 6,131 ordinals, and 23 page numbers or years that end a reference ("21–49. internet üzerinden") | 23 of 6,154 (only the 23 that are not ordinals) | 6,129 of 6,154 with espeak-ng/espeak-ng#2724: 6,129 of the ordinals, none of the 23 | 6129 / 23 |
| espeak-ng: sentences with numbers, read like the checked reference | 150 of 185 (81.1%, 74.8–86.1) | 160 of 185 (86.5%, 80.8–90.7) | 10 / 0 |
| espeak-ng: ordinals before a capitalised word, held-out sample | 0 of 272 | 270 of 272 with [a branch](https://github.com/dorukdumlu/espeak-ng/tree/tr-ordinal-capital); 6 of the 19 numbers that are not ordinals now read as ordinals | 270 / 6 |
| espeak-ng: a bank's voice-agent formats (amounts, dates, IBAN, rates) | 49 of 102 (48.0%, 38.6–57.6) | 81 of 102 with local branches for suffixes, units and money | 32 / 0 |
| espeak-ng: dates and times in Wikipedia and Wikinews sentences, held out | 10 of 98 | 97 of 98 with a local branch | 87 / 0 |
| Home Assistant: Turkish time and date questions understood | 0 of 25 | 25 of 25 with OHF-Voice/intents#4378 and a date branch | 25 / 0 |
| Home Assistant: answers right, with realistic devices | 5 of 10 | 8 of 10 with OHF-Voice/intents#4383 | 3 / 0 |

The espeak-ng work is split into small changes, each measured on its own in RESULTS.md. The two ordinal branches are public;
the local ones in the table are not yet.

### Text normalizers on the same suites

The text a speech synthesizer gets can be rewritten first by a normalizer. Five ways of doing that, scored on the
same items (`eval/tn_command.py`):

| suite | num2words | Qwen 2.5 7B, 4-bit, laptop GPU | Qwen 2.5 72B, 4-bit, A100 | Claude Opus 5.5 | NeMo (NVIDIA/NeMo-text-processing#547) |
|---|---|---|---|---|---|
| sentences with numbers | 32 / 185 | 22 / 185 | 112 / 185 | 150 / 185 | not scored: the references are its output |
| assistant formats | 3 / 31 | 8 / 31 | 16 / 31 | 30 / 31 | 31 / 31 |
| banking formats | 10 / 102 | 17 / 102 | 43 / 102 | 98 / 102 | 85 / 102 |
| amounts of money, held out | 3 / 76 | 7 / 76 | 47 / 76 | 72 / 76 | not scored |
| dates and times, held out | 2 / 98 | 9 / 98 | 40 / 98 | 94 / 98 | not scored |

## What the suites found

**A small local model reads amounts as other amounts.** Qwen 2.5 7B, the size that fits on an 8 GB GPU, given the
same instruction as Claude, reads "1.250,50 TL" as "bir bin beş yüz kuruş elli TL", "0,75 TL" as "yirmi beş
kuruş" and "1975'te" as "yüz yedi milyon yedi bin beşte", and adds words ("09:00'da" becomes "dokuz buçukta
başlıyor"). For a bank's voice agent that is worse than leaving the digits: it says a wrong amount in a fluent
sentence. It took 0.84 s per sentence (median) on that GPU.

**A model a bank could host makes the same errors, less often.** Qwen 2.5 72B, the same family and instruction on
one A100 80 GB, passes 43 of the 102 bank formats. In 20 of them it says a different value: "1.250,50 TL" is "bir
bin iki yüz elli kuruş", "0,75 TL" is "sıfır virgül yirmi beş lira", every 2027 date has "bin yirmi yedi",
"10:15'te" is "on bir beşte", "09:00-17:00" is "dokuz buçuk ile on yedi buçuk". It also expands acronyms into
names that do not exist: "BSMV" is "Birleşik Şirketler Madencilik ve Taşınmazlar", "KVKK" is "Kısa Vade Kredi
Kurumu". The other 35 failures keep the value ("Türk lirası", "kurus" for "kuruş", acronyms spelled out where the suite keeps
them). It took 1.97 s per sentence (median), including the network round trip.

**Reading the numbers back out of the answer catches those errors.** `eval/value_check.py` turns a spoken form back
into its values (numbers, lira and kuruş, percent and minus signs) and compares them with the digits of the written
text, so an agent can fall back to a rule reading when they differ. Written against the references and committed
before it saw any answer, it refuses all 20 of Qwen 2.5 72B's wrong values on the bank formats and none of the 43
items it passed, and 632 of 649 references with one number word changed at random. The 17 it lets through leave
out a "bin", "yüz" or "milyon" where the rest reads as the same digits ("üç iki yüz elli" for 3.250). Version 2
(`eval/value_check_v2.py`, written after those misses were seen and committed before it was rerun) requires an
amount to be said as one number and allows other groupings only for a plain digit string, which may be a code. On
a new random draw of changed references it refuses 647 of 654 (version 1: 633); of the 7 it lets through, 5 are a
telephone number or code grouped another way, the same digits, and 2 are value errors with no amount marker
("MS 735" as "yedi otuz beş", "250 USD" as "iki elli dolar"). It refuses no reference that version 1 accepts. On
Claude's answers both versions refuse 3, none of them a value error ("fifty Cent", "kg/m2" without the 2, a
month-first date). [results/VALUE_CHECK.md](results/VALUE_CHECK.md) has the tables.

**A large model reads them well, and its failures are mostly conventions.** Of Claude's 55 failures on the first
run, 6 were misreadings (a suffix written apart, "haziran da"; "ef" for the F of KKDF). Most of the rest were
readings the suites did not accept: acronyms spelled out where the number suite leaves them as written, "Türk
lirası" before kuruş. Seven were references that were too strict or wrong ("ila" in a range, a month-first date);
those were changed, which raised Claude's score by seven items (`results/answers/tn/` has every answer). Latency
and cost were not measured.

**num2words is not a normalizer.** Replacing digits with words leaves "TL", "%", dates, times and suffixes as they
are ("dört'e"), and num2words writes a Turkish number as one word ("binikiyüzelli"); with spaces ignored it passes
149 of the 185 number sentences, and 31 of the 102 bank formats. num2words 0.5.14 also reads `Decimal("3.45")`
as an empty string.

**Upstream espeak-ng reads half of a bank's formats wrong.** "1.250,50 TL" is "bin iki yüz elli virgül elli te le",
"05.02.2027" is "sıfır beş nokta sıfır iki nokta iki bin yirmi yedi", "17:00" is "on yedi sıfır sıfır", and a suffix
after a number is read as a word of its own ("4'ü" as "dört ü"). Rules for suffixes, units, lira and kuruş, and
dates and times, each written against the banking suite and scored once on sentences drawn afterwards, bring the
held-out money sentences from 25 to 74 of 76 and the dates and times from 10 to 97 of 98, with nothing broken on
any suite.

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
| `data/number-words` | words a number grammar could read as 10 or more, labelled number or not, with the Turkish ITN grammar run with and without its homograph rules | 33,098, labelled sample 440 | Common Voice Turkish sentences |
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
`results/RESULTS.md` and `results/VALUE_CHECK.md`. CI does the same on every push and fails if either changes. NeMo and Home Assistant need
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
- The money and date/time suites are scored on the amounts or dates and times alone for a normalizer, since their
  references leave the other numbers as digits.
- Claude ran as Claude Code subagents, one batch per suite, not through the bare API. The seven references changed
  after reading its answers count in its favour; its scores before the change are in the commit history.
- Work was done with an AI coding assistant; the Turkish phrasing and every label decision are mine.

## Related changes

- NVIDIA/NeMo-text-processing#547: Turkish text normalization
- espeak-ng/espeak-ng#2724: Turkish ordinal numbers
- OHF-Voice/intents#4378: Turkish "saat kaç"
- OHF-Voice/intents#4383: Turkish thermostat answer
- huggingface/open_asr_leaderboard#279: Turkish in the multilingual speech-recognition benchmark, and how its
  scoring treats Turkish text
