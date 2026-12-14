"""Share of candidate tokens that are not numbers, per bucket with Wilson 95% intervals, and weighted."""
import csv
import json
import math
from collections import Counter

rows = list(csv.DictReader(open("sample_labelled.tsv", encoding="utf-8"), delimiter="\t"))
cand = json.load(open("candidates.json", encoding="utf-8"))
TENS = ["yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]


def bucket(w, c):
    if w in TENS:
        return f"{w} bare" if not c else "tens suffixed"
    if w == "milyar":
        return "milyar"
    return f"{w} {'suffixed' if c else 'bare'}"


size = Counter(bucket(r[4], r[5]) for r in cand)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


lab = Counter((r["bucket"], r["label"]) for r in rows)
n_b = Counter(r["bucket"] for r in rows)
est_w = est_i = 0
print("| bucket | tokens in corpus | sampled | not a number | 95% interval | number kept in words |")
print("|---|---|---|---|---|---|")
for b in sorted(n_b, key=lambda b: -size[b]):
    k, n = lab[(b, "W")], n_b[b]
    lo, hi = wilson(k, n)
    est_w += size[b] * k / n
    est_i += size[b] * lab[(b, "I")] / n
    print(f"| {b} | {size[b]} | {n} | {k} of {n} | {lo:.0%}–{hi:.0%} | {lab[(b, 'I')]} of {n} |")
tot = sum(size.values())
print(f"weighted not-a-number: {est_w:.0f} of {tot} ({est_w / tot:.1%}); kept-in-words: {est_i:.0f} ({est_i / tot:.1%})")
# Interval for the weighted share: draw each word's share from its Jeffreys posterior, Beta(k + 1/2, n - k + 1/2),
# and weight by the word's count. Unlike summing per-word Wilson bounds, this does not assume every word is at its
# worst at once, and a word with 0 of 20 still gets some weight.
import random

rnd = random.Random(20261214)
draws = []
for _ in range(20000):
    t = sum(size[b] * rnd.betavariate(lab[(b, "W")] + 0.5, n_b[b] - lab[(b, "W")] + 0.5) for b in n_b)
    draws.append(t / tot)
draws.sort()
lo, hi = draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws))]
print(f"weighted share, 95% interval (Jeffreys, stratified, 20000 draws): {lo:.1%}-{hi:.1%}")
on_suf = size["on suffixed"] * lab[("on suffixed", "W")] / n_b["on suffixed"]
print(f"of the estimated {est_w:.0f} not-a-number tokens, 'on' with a suffix is {on_suf:.0f} ({on_suf / est_w:.0%})")
