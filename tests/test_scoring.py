import pytest
from pathlib import Path
from common import paired, wilson
from frontend import key
from suffix_check import labelled_from_end, stressed_from_end
from tn import SUITES, load, plain, score
from ordinals import bare, is_ordinal_reading
from report import percent


def test_key_ignores_stress_boundaries_and_number_mode_allophones():
    assert key("saˈat ˌonjedˈi") == key("saat on jedi")
    assert key("ˈici") == key("ikɪ")  # "iki" as a number and as a word
    assert key("bˈɛʃ") == key("beʃ")
    assert key("saːt") == key("sat")


def test_key_keeps_real_differences():
    assert key("nɔktˈa otˈuz") != key("otˈuz")
    assert key("deɾedʒˈɛ dʒˈɛ") != key("deɾedʒˈɛ")


def test_ordinal_found_before_the_word():
    assert is_ordinal_reading("'Y:tSY2ndZ'Y k'at", "k'at")


def test_cardinal_is_not_an_ordinal():
    assert not is_ordinal_reading("'Y:tS k'at", "k'at")


def test_ordinal_suffix_inside_the_word_does_not_count():
    # the word itself contains "ndZ'"; only the number before it is checked
    assert not is_ordinal_reading("'Y:tS gendZ'lik", "gendZ'lik")


def test_bare_strips_trailing_punctuation_only():
    assert bare("Ligi'ne,") == "Ligi'ne"
    assert bare("Başbakanıdır.") == "Başbakanıdır"
    assert bare("Ordu") == "Ordu"


def test_plain_handles_turkish_case():
    assert plain("Saat ON YEDİ otuz.") == "saat on yedi otuz"
    assert plain("IŞIK açık") == "ışık açık"


@pytest.mark.parametrize(
    "passed,total,lo,hi",
    [(0, 10, 0.0, 0.2775), (5, 10, 0.2366, 0.7634), (10, 10, 0.7225, 1.0)],
)
def test_wilson(passed, total, lo, hi):
    got = wilson(passed, total)
    assert got == pytest.approx((lo, hi), abs=1e-4)


def test_paired_counts_weighted_items():
    before = {"failures": [{"id": "a", "count": 3}, {"id": "b"}]}
    after = {"failures": [{"id": "b"}, {"id": "c", "count": 2}]}
    d = paired(before, after)
    assert (d["fixed"], d["broken"], d["fixed_count"], d["broken_count"]) == (["a"], ["c"], 3, 2)


@pytest.mark.parametrize(
    "passed,total,shown",
    [(6154, 6156, "99.9"), (1, 10000, "0.1"), (14, 30, "46.7"), (30, 30, "100.0"), (0, 30, "0.0")],
)
def test_percent_is_never_rounded_to_a_false_extreme(passed, total, shown):
    assert percent(passed, total) == shown


@pytest.mark.parametrize(
    "label,expected", [("dokuzDAki", {1}), ("DÖRTtür", {1}), ("üçünCÜ", {0}), ("ONda|onDA", {0, 1})]
)
def test_label_counts_the_stress_from_the_end(label, expected):
    assert labelled_from_end(label) == expected


@pytest.mark.parametrize("word,expected", [("ˌondˌokuzdˈaki", 1), ("dˈœrtːyr", 1), ("icˈijle", 1), ("dokuz", None)])
def test_espeak_stress_counted_from_the_end(word, expected):
    assert stressed_from_end(word) == expected


@pytest.mark.parametrize("name", list(SUITES))
def test_tn_scores_a_reference_as_passed_and_the_written_text_as_failed(name):
    rows = load(name)
    first = score(name, lambda texts: [r["spoken"].split("|")[0] for r in rows])
    assert first["passed"] == first["total"] == len(rows) > 0
    # the written text passes only where it is read as written ("POS cihazı", "FAST ile")
    same = score(name, lambda texts: texts)
    as_written = {r["id"] for r in rows if plain(r["written"]) in {plain(s) for s in r["spoken"].split("|")}}
    assert {r["id"] for r in rows} - {f["id"] for f in same["failures"]} == as_written
    assert len(as_written) <= 2
    with pytest.raises(ValueError):
        score(name, lambda texts: texts[:-1])


def test_a_published_command_has_no_home_directory():
    from tn_command import without_home

    home = str(Path.home())
    assert without_home(home + "/venvs/tn/bin/python") == "~/venvs/tn/bin/python"
    assert without_home(r"C:\Users\someone\AppData\t.json") == r"~\AppData\t.json"
    assert without_home(r"\\wsl.localhost\Ubuntu\home\someone\a.py") == r"~\a.py"
    assert without_home("--model") == "--model"
