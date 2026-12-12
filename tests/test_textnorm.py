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


@pytest.mark.parametrize("text, expected", [
    ("seventy-two (72) hours", "72 hours"),
    ("Forty-eight hours", "48 hours"),
    ("sixty-five (65) years", "65 years"),
    ("three hundred sixty-five (365) days", "365 days"),
    ("three hundred and sixty-five days", "365 days"),
    ("One hundred twenty (120) days", "120 days"),
    ("one hundred-eighty (180) days", "180 days"),
    ("one hundred percent", "100 percent"),
    ("one hundred fifty thousand dollars", "150000 dollars"),
    ("one thousand (1,000) Members", "1000 Members"),
])
def test_compound_and_hundreds_number_words(text, expected):
    """Every tens-and-units word and every hundreds form, not only a fixed list:
    'seventy-two (72)' used to become '70-72' and miss a search for 72."""
    assert numbers(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("one of the following", "1 of the following"),   # as before: a lone number word
    ("twenty four hours", "20 4 hours"),              # tens and units join only with a hyphen
    ("five hundred-dollar limit", "500-dollar limit"),
    ("twenty-first century", "20-first century"),     # ordinals are left as they were
])
def test_number_words_do_not_overreach(text, expected):
    assert numbers(text) == expected


def test_seventy_two_hours_matches_72_hours():
    assert tokens("within seventy-two (72) hours") == tokens("within 72 hours")
