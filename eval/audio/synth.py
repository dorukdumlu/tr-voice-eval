"""Speak phonemes with a Piper voice: one WAV per text, sentences joined as Piper joins them.

By default noise is off (noise_scale and noise_w_scale 0), so the same phonemes give the same audio and two builds
differ only where their phonemes do; --noise uses the voice's own settings, as Piper does, for listening. Needs
piper-tts and onnxruntime.

  python eval/audio/synth.py --voice tr_TR-dfki-medium.onnx phonemes.json wav_dir
"""

import argparse
import json
import wave
from pathlib import Path

import numpy as np
from piper import PiperVoice
from piper.config import SynthesisConfig

SILENCE = 0.2  # seconds between sentences


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--voice", type=Path, required=True)
    p.add_argument("phonemes", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--noise", action="store_true", help="the voice's own noise settings, as Piper uses them")
    args = p.parse_args()
    voice = PiperVoice.load(args.voice)
    config = SynthesisConfig() if args.noise else SynthesisConfig(noise_scale=0.0, noise_w_scale=0.0)
    rate = voice.config.sample_rate
    args.out.mkdir(parents=True, exist_ok=True)
    for item, sentences in json.loads(args.phonemes.read_text(encoding="utf-8")).items():
        parts = []
        for phonemes in sentences:
            audio = voice.phoneme_ids_to_audio(voice.phonemes_to_ids(phonemes), config)
            parts += [audio, np.zeros(int(SILENCE * rate), dtype=np.float32)]
        audio = np.concatenate(parts)
        audio = audio / max(1e-8, float(np.max(np.abs(audio))))
        with wave.open(str(args.out / f"{item.replace('/', '_')}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes((audio * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    main()
