# Listening checks: Piper

The other suites compare phonemes. These check what a Piper voice makes of them: the same text, spoken by
`tr_TR-dfki-medium` with the phonemes of two espeak-ng builds, compared by ear.

## How the audio is made

`eval/audio/phonemize.py` loads `libespeak-ng.so` from a build (`-DBUILD_SHARED_LIBS=ON`) and calls it the way
piper-tts 1.8.0 calls its bundled espeak-ng: `espeak_TextToPhonemesWithTerminator` clause by clause, in IPA, with the
clause punctuation appended. On the 274 texts of the number, assistant and checked suffix suites, upstream master
(ee9fa7c) gives the same phonemes as piper-tts's own espeak-ng (1.52) for 251; the other 23 differ only in "ğ", which
master writes as a long vowel. `eval/audio/synth.py` speaks the phonemes. For listening it uses the voice's own noise
settings (`--noise`), as Piper does.

## Why not a speech recogniser

`eval/audio/transcribe.py` (Whisper large-v3-turbo) and `eval/audio_score.py` were tried and are not used to score:

- Whisper writes numbers as digits, so a wrong reading passes: "dört dür" comes back as "1844'tür".
- Its pass/fail moves more between two renderings of the same phonemes than between two builds. With the voice's
  noise on, two renderings of the upstream phonemes differ in 7 of the 58 checked suffix cases and 35 of the 185
  number sentences. With noise off, upstream passes 36 of 58 and numberSuffixes 33.
- It does not hear stress.

## Round 1: upstream against numberSuffixes

24 pairs where the phonemes of upstream (ee9fa7c) and numberSuffixes (053d21b) differ: 14 from the checked suffix
sample (including -ki, -DIr, -(y)DI, -(y)lA, -lArcA, -lIk and an ordinal) and 10 number sentences. A and B were
assigned at random and the page did not say which was which. I listened and marked A right, B right, both or neither.

| | pairs |
|---|---|
| both right | 13 |
| only numberSuffixes right | 3 ("1844'dür", "9'a", "80'li") |
| only upstream right | 3 ("1903'le", "4'lük", "2007'dir") |
| neither | 5 |

Of the 5, three fail on something else that neither build has: an ordinal before a lower-case word ("12. bölümü",
"11. sıraya", espeak-ng/espeak-ng#2724) and a time with a dot ("08.35'te"). In "1349'dan" the final n is not heard in
either, and "2'yle" is wrong in both.

## Round 2: numberSuffixes against the same with reduced vowels

The suffix's vowels come out tense ("üçle", "yedidir") where espeak-ng reads the same word typed out with the reduced
vowels of `ph_turkish` ("üçlɛ", "yedidɪr"): a number found in `tr_list` counts as `isTranslationGiven`, which turns the
reductions off, and the suffix shares the number's word. `eval/audio/reduce_suffix_vowels.py` applies the reductions to
the suffix, and 13 pairs compared the two.

| | pairs |
|---|---|
| reduced vowels better | 2 |
| as it is better | 2 |
| no difference | 6 |
| neither right | 3 ("4'tü", "2'yle", "4'lük"; in "4'lük" the final k is not heard in either) |

The reductions were not added. "1903'le", which upstream won in round 1, made no difference here.

## What this shows

- The change is heard where the suffix changes the sounds ("dört dür" → "dörttür") or starts with a vowel ("dokuz a"
  → "dokuza").
- In most pairs there is no difference to hear: Piper runs a suffix written as its own word into the number. The
  suffix suite's "joined to the number" check counts these as fixed, so it overstates what a listener gains.
- The three pairs upstream won in round 1 did not repeat in round 2, but 24 pairs are too few to rule out a small
  loss.
- Short forms said on their own can lose a final consonant in both builds ("1349'dan", "4'lük"). They have no final
  punctuation, unlike the sentences; whether that is the cause was not checked.

`listening.tsv` has every pair: which build was A and which B, the choice, and my note.
