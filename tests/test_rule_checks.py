"""The numbers-and-units check (readily/rule_checks.py).

A rule extracted from the Guide must carry the Guide's numbers faithfully: a rule
that says "5 calendar days" where the Guide says "five (5) working days" is flagged
for review before it is checked against the policies."""
import pytest

from rule_checks import facts, fidelity, norm

GUIDE = {
    "s1": "The MCP must respond within five (5) working days.",
    "s2": "Report by January 31 each year.",
    "s3": "At least ten percent of Members, up to 1,000 Members.",
}


@pytest.mark.parametrize("text, expected", [
    ("five (5) working days", "5 working days"),
    ("Twelve months", "12 months"),
    ("1,000 Members", "1000 members"),
    ("ten percent", "10 %"),
    ("the 3rd quarter", "the 3 quarter"),
    ("the first visit", "the first visit"),      # ordinal words are too ambiguous to convert
])
def test_norm(text, expected):
    assert norm(text) == expected


def test_facts_pair_each_number_with_its_unit():
    f = facts("within five (5) business days by January 1, 2026")
    assert ("num", "5", "working day") in f          # business day = working day
    assert ("num", "2026", None) in f
    assert ("month", "january") in f


def test_may_is_a_month_only_before_a_day_or_year():
    assert ("month", "may") not in facts("the Member may ask")
    assert ("month", "may") in facts("effective May 1, 2026")


def rule(obligation, *sources):
    return {"obligation": obligation, "sources": list(sources)}


def test_faithful_rule_passes():
    assert fidelity(rule("Respond within 5 working days", "s1"), GUIDE) == []


def test_written_and_digit_numbers_are_the_same():
    assert fidelity(rule("Respond within five working days", "s1"), GUIDE) == []


def test_changed_unit_is_flagged():
    assert fidelity(rule("Respond within 5 calendar days", "s1"), GUIDE) == [
        "'5 calendar day' but the Guide has 5 with: working day"]


def test_changed_number_is_flagged():
    assert fidelity(rule("Respond within 10 working days", "s1"), GUIDE) == [
        "'10 working day' is not in the cited sentences"]


def test_changed_date_is_flagged():
    assert fidelity(rule("Report by February 28", "s2"), GUIDE) == [
        "month 'february' is not in the cited sentences",
        "number 28 is not in the cited sentences"]


def test_bare_number_matches_the_same_number_with_a_unit():
    assert fidelity(rule("Respond within 5 of receipt", "s1"), GUIDE) == []


def test_percent_and_thousands():
    assert fidelity(rule("10% of Members, at most 1000", "s3"), GUIDE) == []


def test_unknown_source_sentence_is_reported():
    assert fidelity(rule("Respond within 5 working days", "s1", "s9"), GUIDE) == [
        "cites unknown sentence s9"]


def test_numbers_are_read_from_elements_and_dates_too():
    r = {"obligation": "Respond quickly", "sources": ["s1"],
         "elements": ["within 7 working days"], "dates": [{"value": "January 31"}]}
    assert set(fidelity(r, GUIDE)) == {"'7 working day' is not in the cited sentences",
                                       "month 'january' is not in the cited sentences",
                                       "number 31 is not in the cited sentences"}
