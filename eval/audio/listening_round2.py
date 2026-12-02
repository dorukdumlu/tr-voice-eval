"""Second listening round: numberSuffixes as it is against the same with ph_turkish's vowel reductions on the suffix.

Work files (texts.json, ph_<build>.json from phonemize.py, keys, rendered pairs) live in $AUDIO_WORK, default
~/audio-work.

  python eval/audio/listening_round2.py out_dir   # after listening_round1.py and reduce_suffix_vowels.py
"""

import html
import json
import os
import random
import subprocess
import sys
from pathlib import Path

W = Path(os.environ.get("AUDIO_WORK", Path.home() / "audio-work"))
OUT = Path(sys.argv[1])
rng = random.Random(20261204)
texts = json.loads((W / "texts.json").read_text(encoding="utf-8"))
fx = json.loads((W / "ph_suffix-solo.json").read_text(encoding="utf-8"))
lx = json.loads((W / "ph_lax.json").read_text(encoding="utf-8"))
ids = ["k15", "k04", "k24", "k46", "k13", "k10", "k06", "k54", "k20", "k26", "k33", "k23", "k51", "k14"]
items = [f"suffixes/{i}" for i in ids if fx[f"suffixes/{i}"] != lx[f"suffixes/{i}"]]
rng.shuffle(items)
key, ph_a, ph_b = {}, {}, {}
for n, k in enumerate(items, 1):
    pid = f"cd{n:02d}"
    swap = rng.random() < 0.5
    key[pid] = {"item": k, "A": "lax" if swap else "suffix-solo", "B": "suffix-solo" if swap else "lax"}
    ph_a[pid], ph_b[pid] = (lx[k], fx[k]) if swap else (fx[k], lx[k])
(W / "ab2_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
OUT.mkdir(parents=True, exist_ok=True)
for side, ph in (("A", ph_a), ("B", ph_b)):
    f = W / f"ab2_{side}.json"
    f.write_text(json.dumps(ph, ensure_ascii=False), encoding="utf-8")
    d = W / f"ab2_wav_{side}"
    subprocess.run(
        [
            str(Path.home() / "venvs/piper/bin/python"),
            str(Path(__file__).with_name("synth.py")),
            "--noise",
            "--voice",
            str(Path.home() / "piper-voices/tr_TR-dfki-medium.onnx"),
            str(f),
            str(d),
        ],
        check=True,
    )
    for wav in d.glob("*.wav"):
        (OUT / f"{wav.stem}_{side}.wav").write_bytes(wav.read_bytes())
page = (OUT.parent / "ab" / "index.html").read_text(encoding="utf-8")
head, _, _ = page.partition("<section data-id=")
tail = page[page.index('<section><button id="go">') :]
rows = []
for n, k in enumerate(items, 1):
    pid = f"cd{n:02d}"
    choices = "".join(
        f'<label><input type="radio" name="{pid}" value="{v}"> {l}</label>'
        for v, l in (("A", "A daha iyi"), ("B", "B daha iyi"), ("same", "fark yok"), ("none", "ikisi de yanlış"))
    )
    rows.append(f"""<section data-id="{pid}"><h2>{pid}</h2><p class="t">{html.escape(texts[k])}</p>
<div class="p"><span>A</span><audio controls preload="none" src="{pid}_A.wav"></audio></div>
<div class="p"><span>B</span><audio controls preload="none" src="{pid}_B.wav"></audio></div>
<div class="c">{choices}<input type="text" name="{pid}_note" placeholder="not"></div></section>""")
head = head.replace("A/B dinleme: Piper tr_TR-dfki-medium", "A/B dinleme, 2. tur").replace(
    "Hangisi Türkçe konuşan birinin okuyacağı gibi? Sayıya, eke ve vurguya dikkat et.",
    "İkisi de eki sayıya bağlıyor; fark ekin ünlülerinde. Hangisi daha doğal?",
)
(OUT / "index.html").write_text(head + "\n".join(rows) + "\n" + tail, encoding="utf-8")
print(len(items), "pairs")
