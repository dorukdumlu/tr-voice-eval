"""The suites are data: these checks keep them well formed as they grow."""

import csv
import re
import unicodedata
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parent.parent / "data"
SUITES = {
    "numbers/sentences.tsv": ["id", "source", "title", "written", "spoken", "status", "note"],
    "ordinals/occurrences.tsv": ["source", "title", "number", "next_word", "context"],
    "ordinals/capitalised_sample.tsv": ["id", "line", "number", "next_word", "label", "note", "context"],
    "ordinals/capitalised_test.tsv": ["id", "line", "source", "number", "next_word", "label", "note", "context"],
    "assistant/formats.tsv": ["id", "category", "written", "spoken"],
    "banking/formats.tsv": ["id", "category", "written", "spoken", "note"],
    "money/sentences.tsv": ["id", "source", "title", "written", "amounts", "spoken"],
    "datetime/sentences.tsv": ["id", "kind", "source", "title", "written", "spans", "spoken"],
    "intents/ha_tr.tsv": ["id", "expected_intent", "sentence", "origin"],
    "responses/ha_tr.tsv": ["id", "question", "situation", "accepted", "note"],
    "suffixes/cases.tsv": ["id", "split", "written", "spoken", "count"],
    "suffixes/check_sample.tsv": ["id", "case", "written", "spoken", "reading_ok", "stress", "note"],
    "audio/listening.tsv": ["round", "pair", "item", "written", "A", "B", "choice", "preferred", "note"],
}


def rows(name: str) -> list[dict]:
    with open(DATA / name, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


@pytest.mark.parametrize("name,columns", SUITES.items())
def test_columns_and_cells(name, columns):
    text = (DATA / name).read_text(encoding="utf-8")
    assert "\r" not in text, "LF line endings"
    assert unicodedata.is_normalized("NFC", text)
    lines = text.splitlines()
    assert lines[0].split("\t") == columns
    for n, line in enumerate(lines[1:], 2):
        cells = line.split("\t")
        assert len(cells) == len(columns), f"{name}:{n} has {len(cells)} cells"
        # "context" is a window of characters around the match and may start or end with a space
        trimmed = [c for c, col in zip(cells, columns) if col != "context"]
        assert all(c == c.strip() for c in trimmed), f"{name}:{n} has a cell with surrounding spaces"


@pytest.mark.parametrize("name", [n for n, c in SUITES.items() if c[0] == "id"])
def test_ids_unique(name):
    ids = [r["id"] for r in rows(name)]
    assert len(ids) == len(set(ids))


def test_numbers():
    rs = rows("numbers/sentences.tsv")
    assert len(rs) == 200
    assert {r["status"] for r in rs} == {"scored", "excluded"}
    assert sum(r["status"] == "scored" for r in rs) == 185
    for r in rs:
        assert re.search(r"\d", r["written"]), r["id"]
        assert r["status"] == "scored" or r["note"], f"{r['id']}: an excluded row says why"
        assert r["status"] == "excluded" or all(s.strip() for s in r["spoken"].split("|")), r["id"]


def test_assistant():
    for r in rows("assistant/formats.tsv"):
        assert all(s.strip() for s in r["spoken"].split("|")), r["id"]
        assert re.search(r"\d", r["written"]), r["id"]


def test_intents():
    rs = rows("intents/ha_tr.tsv")
    assert {r["origin"] for r in rs} <= {"corpus", "native", "stt", "negative"}
    assert all((r["origin"] == "negative") == (r["expected_intent"] == "none") for r in rs)
    sentences = [r["sentence"] for r in rs]
    assert len(sentences) == len(set(sentences))


def test_responses_match_the_cases_home_assistant_is_asked():
    source = (DATA.parent / "eval/ha/test_tr_responses.py").read_text(encoding="utf-8")
    asked = re.findall(r'\("(r\d\d)", "([^"]+)"', source)
    assert asked == [(r["id"], r["question"]) for r in rows("responses/ha_tr.tsv")]


def test_held_out_sample_shares_no_case_with_the_first():
    first = {r["line"] for r in rows("ordinals/capitalised_sample.tsv")}
    assert not first & {r["line"] for r in rows("ordinals/capitalised_test.tsv")}


def test_suffixes():
    rs = rows("suffixes/cases.tsv")
    assert {r["split"] for r in rs} == {"dev", "test", "thousands"}
    assert sum(r["split"] == "dev" for r in rs) == sum(r["split"] == "test" for r in rs)
    for r in rs:
        number, suffix = r["written"].split("'")
        assert re.fullmatch(r"[\d.]+(,\d{1,2})?", number) and suffix.isalpha(), r["id"]
        assert r["spoken"] and int(r["count"]) > 0, r["id"]


def test_checked_sample():
    cases = {r["id"]: r for r in rows("suffixes/cases.tsv")}
    for r in rows("suffixes/check_sample.tsv"):
        assert r["case"] == "constructed" or cases[r["case"]]["written"] == r["written"], r["id"]
        assert r["reading_ok"] == "e" or (r["reading_ok"] == "h" and r["note"]), r["id"]
        for form in r["stress"].split("|"):
            assert re.fullmatch(r"[a-zçğıöşü]*[A-ZÇĞİÖŞÜ]+[a-zçğıöşü]*", form), r["id"]


def test_listening_pairs_name_both_builds_and_a_choice():
    for r in rows("audio/listening.tsv"):
        assert r["A"] != r["B"], r["pair"]
        assert r["choice"] in {"A", "B", "both", "same", "none"}, r["pair"]
        assert r["item"].split("/")[0] in {"numbers", "suffixes"}, r["pair"]


def test_banking():
    rs = rows("banking/formats.tsv")
    assert len(rs) == 102
    for r in rs:
        assert re.search(r"\d|[A-ZÇĞİÖŞÜ]\.?[A-ZÇĞİÖŞÜ]", r["written"]), r["id"]
        readings = r["spoken"].split("|")
        assert all(s.strip() and not re.search(r"\d", s) for s in readings), r["id"]
        assert len(readings) == len(set(readings)), r["id"]


@pytest.mark.parametrize(
    "name,size,column", [("money/sentences.tsv", 76, "amounts"), ("datetime/sentences.tsv", 98, "spans")]
)
def test_only_the_spans_differ(name, size, column):
    rs = rows(name)
    assert len(rs) == size
    for r in rs:
        spans = r[column].split(" | ")
        # the text around the spans, in order; each spoken form must be that text with a reading in each gap
        pieces, rest = [], r["written"]
        for s in spans:
            before, found, rest = rest.partition(s)
            assert found, r["id"]
            pieces.append(before)
        pieces.append(rest)
        pattern = re.compile("(.+?)".join(re.escape(x) for x in pieces), re.S)
        for spoken in r["spoken"].split("|"):
            m = pattern.fullmatch(spoken)
            assert m, r["id"]
            assert not any(re.search(r"\d", g) for g in m.groups()), r["id"]
            if column == "spans":  # a date or time is never read with a decimal comma; an amount can be
                assert not any("virgül" in g for g in m.groups()), r["id"]


def test_ordinal_corpus():
    rs = rows("ordinals/occurrences.tsv")
    assert len(rs) == 10120
    assert all(re.fullmatch(r"\d{1,4}", r["number"]) for r in rs)


def test_lower_case_labels_point_into_the_corpus():
    from ordinals import bare

    corpus = {(r["number"], bare(r["next_word"])) for r in rows("ordinals/occurrences.tsv")}
    for r in rows("ordinals/lower_case_labels.tsv"):
        assert r["label"] in {"cardinal", "either"}, r
        assert r["note"], r
        assert r["word"][:1].islower(), r
        assert (r["number"], r["word"]) in corpus, r


@pytest.mark.parametrize("name", ["ordinals/capitalised_sample.tsv", "ordinals/capitalised_test.tsv"])
def test_capitalised_samples_point_into_the_corpus(name):
    corpus = rows("ordinals/occurrences.tsv")
    sample = rows(name)
    assert len(sample) == 300
    for r in sample:
        assert r["label"] in {"ordinal", "cardinal", "either"}, r["id"]
        assert r["label"] == "ordinal" or r["note"], f"{r['id']}: a non-ordinal label says why"
        source = corpus[int(r["line"]) - 2]
        assert (source["number"], source["next_word"], source["context"]) == (
            r["number"],
            r["next_word"],
            r["context"],
        ), r["id"]
        assert r["next_word"][:1].isupper(), r["id"]
