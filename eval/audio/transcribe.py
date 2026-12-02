"""Transcribe a directory of WAVs with faster-whisper: greedy, Turkish, no timestamps, no previous-text conditioning.

python eval/audio/transcribe.py wav_dir hyp.json [--model mobiuslabsgmbh/faster-whisper-large-v3-turbo]
"""

import argparse
import json
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

RATE = 16000


def load(path: Path) -> np.ndarray:
    """A mono 16-bit WAV as float32 at 16 kHz, resampled in the frequency domain (band-limited, no aliasing).
    Read here rather than by faster-whisper, whose PyAV call does not match current PyAV."""
    with wave.open(str(path)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    n = round(len(x) * RATE / rate)
    spectrum = np.fft.rfft(x)[: n // 2 + 1]
    return (np.fft.irfft(spectrum, n) * n / len(x)).astype(np.float32)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("wavs", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--model", default="mobiuslabsgmbh/faster-whisper-large-v3-turbo")
    args = p.parse_args()
    model = WhisperModel(args.model, device="cuda", compute_type="float16")
    out = {}
    for wav in sorted(args.wavs.glob("*.wav")):
        segments, _ = model.transcribe(
            load(wav),
            language="tr",
            beam_size=1,
            temperature=0.0,
            without_timestamps=True,
            condition_on_previous_text=False,
            vad_filter=False,
        )
        out[wav.stem] = " ".join(s.text.strip() for s in segments).strip()
    args.out.write_text(json.dumps({"model": args.model, "hyp": out}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out), "transcribed")


if __name__ == "__main__":
    main()
