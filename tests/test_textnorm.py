"""Word normalisation for keyword search (readily/textnorm.py).

The policies and the Guide write the same thing in different ways, and keyword
search only works if both sides reduce to the same tokens."""
import pytest

from textnorm import numbers, tokens


@pytest.mark.parametrize("text, expected", [
    ("twelve (12) months", "12 months"),
    ("Twelve months", "12 months"),
    ("twenty-four (24) hours", "24 hours"),
    ("thirty (30) calendar days", "30 calendar days"),
    ("12 months", "12 months"),
])
def test_numbers_written_as_words_become_digits(text, expected):
    assert numbers(text) == expected


@pytest.mark.parametrize("a, b", [
    ("twelve (12) months", "12 months"),
    ("72-hour", "72 hours"),
    ("Authorizations", "authorized"),
    ("the Member’s plan", "the Member's plan"),
    ("thirty (30) days", "thirty days"),
])
def test_different_wordings_give_the_same_tokens(a, b):
    assert tokens(a) == tokens(b)


def test_stop_words_are_dropped():
    assert tokens("the plan of the Member") == ["plan", "member"]


def test_policy_ids_and_apl_numbers_stay_whole():
    assert tokens("GG.1503 cites APL 25-008") == ["gg.1503", "cite", "apl", "25-008"]


def test_decimal_numbers_stay_whole():
    assert "1.5" in tokens("a 1.5 FTE ratio")


@pytest.mark.xfail(strict=True, reason=(
    "Known bug: compound number words outside the fixed list are split, so "
    "'seventy-two (72)' becomes '70-72' and does not match '72'. About 200 policy "
    "clauses use such words (seventy-two, sixty-five, forty-eight ...). Fixing it "
    "changes the keyword index, so it waits for a search re-evaluation."))
@pytest.mark.parametrize("text", ["seventy-two (72) hours", "forty-eight hours"])
def test_compound_number_words(text):
    assert tokens(text)[0] in ("72", "48")
