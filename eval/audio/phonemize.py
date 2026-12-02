"""Phonemes for Piper from an espeak-ng shared library, the way Piper's own phonemizer makes them.

Piper (piper-tts 1.x) calls espeak_TextToPhonemesWithTerminator clause by clause, in IPA, appends the clause's
punctuation, splits the result into NFD code points and groups clauses into sentences. This does the same with a
libespeak-ng.so built from any commit, so a Piper voice can be heard with that commit's phonemes. One library per
process: two builds of the same soname cannot be loaded side by side.

  python eval/audio/phonemize.py --lib /path/to/build-shared texts.json phonemes.json
  python eval/audio/phonemize.py --piper texts.json phonemes.json     # Piper's bundled espeak-ng, for comparison

texts.json is {"id": "text", ...}; the output is {"id": [[phoneme, ...] per sentence], ...}.
"""

import argparse
import ctypes
import json
import re
import unicodedata
from pathlib import Path

CLAUSE_TYPE_SENTENCE = 0x00080000
# terminator & 0x000FFFFF -> the punctuation Piper appends (translate.h: CLAUSE_PERIOD, CLAUSE_COMMA, ...)
PUNCTUATION = {0x00080028: ".", 0x00082028: "?", 0x0008302D: "!", 0x00041014: ",", 0x0004001E: ":", 0x0004101E: ";"}
ESPEAK_PHONEMES_IPA = 0x02
AUDIO_OUTPUT_SYNCHRONOUS = 0x02


class Library:
    def __init__(self, build: Path, voice: str = "tr"):
        self.lib = ctypes.CDLL(str(build / "src/libespeak-ng/libespeak-ng.so"))
        self.lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        self.lib.espeak_TextToPhonemesWithTerminator.restype = ctypes.c_char_p
        self.lib.espeak_TextToPhonemesWithTerminator.argtypes = [
            ctypes.POINTER(ctypes.c_char_p),
            ctypes.c_int,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_int),
        ]
        if self.lib.espeak_Initialize(AUDIO_OUTPUT_SYNCHRONOUS, 0, str(build).encode(), 0) < 0:
            raise SystemExit(f"espeak-ng did not start from {build}")
        if self.lib.espeak_SetVoiceByName(voice.encode()) != 0:
            raise SystemExit(f"no voice {voice}")

    def clauses(self, text: str) -> list[tuple[str, str, bool]]:
        buf = ctypes.c_char_p(text.encode())
        out = []
        while buf.value:
            terminator = ctypes.c_int(0)
            ph = self.lib.espeak_TextToPhonemesWithTerminator(
                ctypes.byref(buf), 0, ESPEAK_PHONEMES_IPA, ctypes.byref(terminator)
            )
            t = terminator.value
            out.append(((ph or b"").decode(), PUNCTUATION.get(t & 0x000FFFFF, ""), bool(t & CLAUSE_TYPE_SENTENCE)))
        return out


class Piper:
    def __init__(self, voice: str = "tr"):
        from piper import espeakbridge
        from piper.phonemize_espeak import ESPEAK_DATA_DIR

        espeakbridge.initialize(str(ESPEAK_DATA_DIR))
        espeakbridge.set_voice(voice)
        self.bridge = espeakbridge

    def clauses(self, text: str) -> list[tuple[str, str, bool]]:
        return self.bridge.get_phonemes(text)


def sentences(clauses: list[tuple[str, str, bool]]) -> list[list[str]]:
    """piper.phonemize_espeak.EspeakPhonemizer.phonemize, without vowel clusters (none for Turkish)."""
    out, current = [], []
    for phonemes, terminator, end in clauses:
        phonemes = re.sub(r"\([^)]+\)", "", phonemes) + terminator
        if terminator in (",", ":", ";"):
            phonemes += " "
        current.extend(unicodedata.normalize("NFD", phonemes))
        if end:
            out.append(current)
            current = []
    if current:
        out.append(current)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--lib", type=Path, help="espeak-ng build directory with BUILD_SHARED_LIBS=ON")
    g.add_argument("--piper", action="store_true", help="the espeak-ng bundled with piper-tts")
    p.add_argument("texts", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    engine = Piper() if args.piper else Library(args.lib)
    texts = json.loads(args.texts.read_text(encoding="utf-8"))
    result = {i: sentences(engine.clauses(t)) for i, t in texts.items()}
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
