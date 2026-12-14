"""Read the ITN output back with the Turkish TN grammar; a number whose value changed shows up as a difference."""
import re
import sys

from nemo_text_processing.text_normalization.normalize import Normalizer

B = sys.argv[1]
inp = [l.rstrip("\n") for l in open(f"{B}/itn_in.txt", encoding="utf-8")]
out = [l.rstrip("\n").split(" -> ", 1)[1].split(" | ")[0] for l in open(f"{B}/itn_out.txt", encoding="utf-8") if " -> " in l]
tn = Normalizer(input_case="cased", lang="tr", cache_dir="/tmp/tr_tn_cache")


def norm(s):
    s = s.replace("I", "ı").replace("İ", "i").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


n = 0
for k, (i, o) in enumerate(zip(inp, out)):
    if not re.search(r"\d", o):
        continue
    n += 1
    back = tn.normalize(o, verbose=False)
    if norm(back) != norm(i):
        print(f"{k + 1}\n  in:   {i}\n  itn:  {o}\n  back: {back}")
print("sentences with digits:", n)
