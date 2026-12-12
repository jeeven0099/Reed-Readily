"""The verdict rule and the quote check (readily/verdict.py).

Reed proposes a status and a quote for each element. The code then decides the
verdict: a quote that is not really in the cited clause counts as not met, and the
overall verdict is computed from the element statuses, not taken from the model."""
import pytest

from conftest import answer, clause, element
from verdict import align, check, overall

HOSPICE = clause("GG.1503:II.A.1",
                 "The following Hospice Care services as determined by the Member’s enrollment "
                 "shall be covered:   routine home care, continuous home care and respite care.")
NOTICE = clause("GG.1503:II.F.3", "The Hospice provider shall notify CalOptima Health within "
                "thirty (30) calendar days of the start of service.")


# ------------------------------------------------------------------ the verdict rule

@pytest.mark.parametrize("statuses, expected", [
    ([], "not_covered"),
    (["met"], "covered"),
    (["met", "met", "met"], "covered"),
    (["met", "not_met"], "partial"),
    (["not_met", "not_met"], "not_covered"),
    (["met", "conflict"], "conflict"),
    (["not_met", "conflict", "met"], "conflict"),
])
def test_overall_verdict(statuses, expected):
    assert overall(statuses) == expected


# ------------------------------------------------------------------ the quote check

def test_exact_quote_is_verified_and_cited():
    out = check(answer([element("covers respite care", "met", HOSPICE["id"], "respite care")]), [HOSPICE])
    e = out["elements"][0]
    assert e["quote_verified"] is True
    assert e["status"] == "met"
    assert (e["policy"], e["pages"]) == ("GG.1503", [3, 3])
    assert out["verdict"] == "covered" and out["answer"] == "Yes"
    assert out["citations"][0]["quote"] == "respite care"


def test_quote_match_ignores_case_spacing_and_curly_quotes():
    quote = "as determined by the member's enrollment shall be covered: routine home care"
    out = check(answer([element("x", "met", HOSPICE["id"], quote)]), [HOSPICE])
    assert out["elements"][0]["quote_verified"] is True


def test_invented_quote_is_downgraded_to_not_met():
    made_up = "hospice care shall be covered for all members without limit"
    out = check(answer([element("covers hospice", "met", HOSPICE["id"], made_up)]), [HOSPICE])
    e = out["elements"][0]
    assert e["quote_verified"] is False
    assert (e["claimed_status"], e["status"]) == ("met", "not_met")
    assert e["note"].startswith("quote not found in the cited clause")
    assert out["verdict"] == "not_covered" and out["answer"] == "No"
    assert out["citations"] == []


def test_real_quote_from_the_wrong_clause_is_not_verified():
    out = check(answer([element("x", "met", HOSPICE["id"], "thirty (30) calendar days")]),
                [HOSPICE, NOTICE])
    assert out["elements"][0]["quote_verified"] is False


def test_empty_quote_is_not_verified():
    out = check(answer([element("x", "met", HOSPICE["id"], "   ")]), [HOSPICE])
    assert out["elements"][0]["status"] == "not_met"


def test_conflict_needs_a_real_quote_too():
    out = check(answer([element("x", "conflict", NOTICE["id"], "within ninety days")], "conflict"),
                [NOTICE])
    assert out["elements"][0]["status"] == "not_met"
    assert out["verdict"] == "not_covered"


def test_model_verdict_is_kept_but_not_trusted():
    els = [element("a", "met", HOSPICE["id"], "respite care"), element("b", "not_met")]
    out = check(answer(els, verdict="covered"), [HOSPICE])
    assert out["model_verdict"] == "covered"
    assert out["verdict"] == "partial"
    assert out["answer"] == "No"            # Yes only when covered


def test_sub_item_id_falls_back_to_the_shown_clause():
    out = check(answer([element("x", "met", "GG.1503:II.A.1.a", "continuous home care")]), [HOSPICE])
    e = out["elements"][0]
    assert e["quote_verified"] is True
    assert (e["cited_as"], e["clause_id"]) == ("GG.1503:II.A.1.a", HOSPICE["id"])


def test_quote_traced_to_the_member_sub_item_and_its_page():
    part = clause("GG.1503:II.A", "Coverage. 1. Routine home care. 2. Respite care for five days.",
                  members=[{"id": "GG.1503:II.A.1", "text": "1. Routine home care.", "pages": [2, 2]},
                           {"id": "GG.1503:II.A.2", "text": "2. Respite care for five days.", "pages": [3, 3]}])
    out = check(answer([element("x", "met", "GG.1503:II.A", "respite care for five days")]), [part])
    e = out["elements"][0]
    assert (e["part_id"], e["pages"]) == ("GG.1503:II.A.2", [3, 3])


def test_quote_from_a_definition_is_verified():
    d = {"id": "GG.1503:def:Hospice Care", "definition": "Hospice Care means palliative care for a "
         "terminally ill Member.", "policy": "GG.1503", "title": "Hospice", "pages": [1, 1]}
    out = check(answer([element("x", "met", d["id"], "palliative care for a terminally ill member")]),
                [HOSPICE], defs=[d])
    assert out["elements"][0]["quote_verified"] is True


def test_quote_from_a_parent_heading_is_verified():
    sub = clause("FF.2003:III.F.1", "1. Submit the claim.", heading="The Provider shall bill monthly.")
    out = check(answer([element("x", "met", "FF.2003:III.F", "shall bill monthly")]), [sub])
    e = out["elements"][0]
    assert e["quote_verified"] is True and e["clause_id"] == "FF.2003:III.F"


def test_follows_element_inherits_its_met_parent():
    stored = [{"text": "pays for respite care"},
              {"text": "this applies to respite care", "role": "follows", "of": 1}]
    els = [element("pays for respite care", "met", HOSPICE["id"], "respite care"),
           element("this applies to respite care", "not_met")]
    out = check(answer(els), [HOSPICE], stored_elements=stored)
    follow = out["elements"][1]
    assert follow["status"] == "met" and follow["claimed_status"] == "not_met"
    assert follow["quote"] == "respite care"
    assert out["verdict"] == "covered"


def test_follows_element_stays_not_met_when_parent_is_not_met():
    stored = [{"text": "a"}, {"text": "b", "role": "follows", "of": 1}]
    out = check(answer([element("a", "not_met"), element("b", "not_met")]), [HOSPICE],
                stored_elements=stored)
    assert [e["status"] for e in out["elements"]] == ["not_met", "not_met"]


# ------------------------------------------------------------------ matching stored elements

def test_align_counts_an_unanswered_element_as_not_met():
    out, problems = align([element("first part", "met", "X:1", "q")], ["first part", "second part"])
    assert [e["status"] for e in out] == ["met", "not_met"]
    assert problems == ["not answered: second part"]


def test_align_matches_slightly_reworded_elements_by_position():
    out, problems = align([element("First part.", "met"), element("2nd part", "not_met")],
                          ["first part", "second part"])
    assert [e["element"] for e in out] == ["first part", "second part"]
    assert problems == []


def test_align_keeps_and_flags_an_extra_element():
    out, problems = align([element("a", "met"), element("unasked", "met")], ["a"])
    assert out[-1]["extra"] is True
    assert problems == ["extra element: unasked"]
