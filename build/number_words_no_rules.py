"""Write the no-rules baseline: the same grammar with the homograph exclusions emptied."""
import sys

p = sys.argv[1]
s = open(p, encoding="utf-8").read()
reps = [
    ('numbers = spoken - below_ten - spoken_for(NOT_DIGITS) - (words_before + scale + space + "bir")', "numbers = spoken - below_ten"),
    ("plain = (numbers - pynini.union(*NOT_ALONE)) @ spoken_to_digits", "plain = numbers @ spoken_to_digits"),
    ("suffix_numbers = numbers - pynini.union(*NOT_ALONE) - ends_in_common", "suffix_numbers = numbers"),
    ('with_suffix = (pynini.project(with_suffix, "input") - not_numbers) @ with_suffix\n', ""),
    ('NOT_AFTER = {"bir": ("lIk",)}', "NOT_AFTER = {}"),
    ("cased((not_common + letters - not_number_words) |", "cased((not_common + letters) |"),
]
for a, b in reps:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s)
