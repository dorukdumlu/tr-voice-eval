"""Build the A/B listening page: the same text through Piper with upstream and with numberSuffixes phonemes.

Pairs are drawn where the phonemes differ: 14 from the suffix sample (every category the stress rule treats
differently, then at random) and 10 sentences from the number suite. A and B are assigned at random by a fixed seed;
the key stays out of the page.

Work files (texts.json, ph_<build>.json from phonemize.py, keys, rendered pairs) live in $AUDIO_WORK, default
~/audio-work.

  python eval/audio/listening_round1.py out_dir
"""

import csv
import html
import json
import os
import random
import subprocess
import sys
from pathlib import Path

W = Path(os.environ.get("AUDIO_WORK", Path.home() / "audio-work"))
R = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1])
SEED = 20261203
rng = random.Random(SEED)

texts = json.loads((W / "texts.json").read_text(encoding="utf-8"))
up = json.loads((W / "ph_upstream.json").read_text(encoding="utf-8"))
fx = json.loads((W / "ph_suffix-solo.json").read_text(encoding="utf-8"))
differ = [k for k in texts if up[k] != fx[k]]

sample = {
    r["id"]: r for r in csv.DictReader(open(R / "data/suffixes/check_sample.tsv", encoding="utf-8"), delimiter="\t")
}
must = [
    "k01",
    "k10",
    "k15",
    "k20",
    "k46",
    "k50",
    "k54",
    "k05",
    "k04",
]  # -ki, -DIr, -(y)lA, -lArCA, -(y)DI, ordinal, -lIk
suffix_items = [f"suffixes/{i}" for i in must if f"suffixes/{i}" in differ]
rest = [k for k in differ if k.startswith("suffixes/") and k not in suffix_items]
suffix_items += rng.sample(rest, 14 - len(suffix_items))
number_items = rng.sample([k for k in differ if k.startswith("numbers/")], 10)
items = suffix_items + number_items
rng.shuffle(items)

key, ph_a, ph_b = {}, {}, {}
for n, k in enumerate(items, 1):
    pid = f"ab{n:02d}"
    swap = rng.random() < 0.5
    key[pid] = {"item": k, "A": "suffix-solo" if swap else "upstream", "B": "upstream" if swap else "suffix-solo"}
    ph_a[pid] = (fx if swap else up)[k]
    ph_b[pid] = (up if swap else fx)[k]
(W / "ab_key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
OUT.mkdir(parents=True, exist_ok=True)
for side, ph in (("A", ph_a), ("B", ph_b)):
    f = W / f"ab_{side}.json"
    f.write_text(json.dumps(ph, ensure_ascii=False), encoding="utf-8")
    d = W / f"ab_wav_{side}"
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

rows = []
for n, k in enumerate(items, 1):
    pid = f"ab{n:02d}"
    t = html.escape(texts[k])
    rows.append(f"""<section data-id="{pid}"><h2>{pid}</h2><p class="t">{t}</p>
<div class="p"><span>A</span><audio controls preload="none" src="{pid}_A.wav"></audio></div>
<div class="p"><span>B</span><audio controls preload="none" src="{pid}_B.wav"></audio></div>
<div class="c">{''.join(f'<label><input type="radio" name="{pid}" value="{v}"> {l}</label>' for v, l in (("A", "A doğru"), ("B", "B doğru"), ("both", "ikisi de doğru"), ("none", "ikisi de yanlış")))}
<input type="text" name="{pid}_note" placeholder="not (vurgu, ek, tuhaflık)"></div></section>""")

page = (
    """<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>A/B dinleme</title><style>
:root{--bg:#fff;--fg:#1a1a1a;--mute:#666;--line:#ddd;--acc:#2456c4}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#eee;--mute:#aaa;--line:#333;--acc:#7aa2ff}}
body{background:var(--bg);color:var(--fg);font:16px/1.45 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:16px}
h1{font-size:20px}h2{font-size:14px;color:var(--mute);margin:0}section{border-top:1px solid var(--line);padding:14px 0}
.t{font-size:18px;margin:6px 0 10px}.p{display:flex;align-items:center;gap:10px;margin:4px 0}.p span{width:16px;font-weight:600}
audio{width:100%;max-width:520px}.c{display:flex;flex-wrap:wrap;gap:12px;margin-top:8px}.c input[type=text]{flex:1 1 220px;padding:4px}
button{font:inherit;padding:8px 14px;border:1px solid var(--acc);background:none;color:var(--acc);border-radius:6px;cursor:pointer}
textarea{width:100%;height:120px;margin-top:8px;font:13px monospace;background:var(--bg);color:var(--fg)}
</style></head><body><h1>A/B dinleme: Piper tr_TR-dfki-medium</h1>
<p>Her satırda aynı metin iki farklı fonem dizisiyle okunuyor. Hangisi Türkçe konuşan birinin okuyacağı gibi? Sayıya, eke ve vurguya dikkat et. Sıra rastgele.</p>
"""
    + "\n".join(rows)
    + """
<section><button id="go">Sonuçları göster</button><textarea id="out" readonly></textarea></section>
<script>
document.getElementById('go').onclick=()=>{const lines=[];document.querySelectorAll('section[data-id]').forEach(s=>{const id=s.dataset.id;
const c=s.querySelector('input[type=radio]:checked');const n=s.querySelector('input[type=text]').value.replace(/\\t/g,' ');
lines.push([id,c?c.value:'',n].join('\\t'))});const o=document.getElementById('out');o.value=lines.join('\\n');o.select();
try{navigator.clipboard.writeText(o.value)}catch(e){}};
</script></body></html>"""
)
(OUT / "index.html").write_text(page, encoding="utf-8")
print(
    len(items),
    "pairs;",
    sum(k.startswith("suffixes/") for k in items),
    "suffix,",
    sum(k.startswith("numbers/") for k in items),
    "numbers",
)
