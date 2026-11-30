# Intent suite (Home Assistant)

Turkish questions for `HassGetCurrentTime` and `HassGetCurrentDate`, and five that must not match either.

| origin | meaning |
|---|---|
| `corpus` | seen in OPUS-100 en-tr where the English side asks for the time or date (`build/opus_*_questions.py`) |
| `native` | phrasings a native speaker gave, not seen in the corpus sample |
| `stt` | how speech-to-text hands the question over: capitals, "Lütfen", a question mark |
| `negative` | close to a question but not one ("Bugün ne?", "Bugün hava nasıl"), or not supported ("Saat 2 oldu mu?") |

In OPUS-100 en-tr (1M pairs), 103 pairs ask for the time and 22 for the date or the day; bare "saat kaç" is 52 of the
90 Turkish time questions, "bugün günlerden ne" the most common day question. Subtitles are mostly translated, so
these counts are a sanity check on the phrasings, not a frequency list.
