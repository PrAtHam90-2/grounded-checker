import json
from pathlib import Path

import pytest

from checker import _is_negated, _overlap, check


EXAMPLES = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda example: example["name"])
def test_examples(example):
    actual = check(example["reference"], example["answer"])
    assert [item.verdict for item in actual] == example["expected"]


def test_number_mismatch_is_contradicted():
    result = check("Returns are accepted within 30 days.", "Returns are accepted within 60 days.")
    assert result[0].verdict == "contradicted"


def test_negation_mismatch_is_contradicted():
    result = check("Customers can return opened items.", "Customers cannot return opened items.")
    assert result[0].verdict == "contradicted"


def test_negation_words_are_excluded_from_overlap():
    assert _overlap("Cats are not allowed.", "Cats are allowed.") == 1.0


def test_curly_apostrophe_and_unlisted_nt_contraction_are_negation():
    assert _is_negated("Customers shan’t return items.")
    result = check("Customers shall return items.", "Customers shan’t return items.")
    assert result[0].verdict == "contradicted"


def test_unicode_curly_apostrophe_is_normalized_before_tokenizing():
    claim = "Customers shan" + chr(0x2019) + "t return items."
    assert _is_negated(claim)


def test_number_words_are_normalized_for_number_check():
    equivalent = check("Refunds arrive within 30 days.", "Refunds arrive within thirty days.")
    mismatched = check("Refunds arrive within 30 days.", "Refunds arrive within sixty days.")
    assert equivalent[0].verdict == "supported"
    assert mismatched[0].verdict == "contradicted"


@pytest.mark.parametrize("number_word, digits", [("seventy", "70"), ("eighty", "80"), ("hundred", "100")])
def test_additional_number_words_are_normalized(number_word, digits):
    result = check(
        f"Returns are accepted within {digits} days.",
        f"Returns are accepted within {number_word} days.",
    )
    assert result[0].verdict == "supported"


def test_light_suffix_stemming_matches_surface_forms():
    assert _overlap("Customers returned items.", "Customer returns items.") == 1.0


def test_empty_answer_returns_no_claims():
    assert check("Returns are accepted within 30 days.", "") == []


@pytest.mark.xfail(reason="The checker splits on sentence punctuation, not conjunctions; a compound sentence gets one verdict.")
def test_compound_sentence_gets_separate_claim_verdicts():
    result = check(
        "Returns are accepted within 30 days. Refunds go to the original card.",
        "Returns are accepted within 30 days, but refunds are paid in cash.",
    )
    assert [item.verdict for item in result] == ["supported", "unsupported"]
