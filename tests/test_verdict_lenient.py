"""Lenient mode of the quote check (readily/verdict.py, check and unrelated).

In lenient mode Reed may show one element with up to three clauses together. The code
accepts that only if every quote is word for word in its clause and the cited policies
are related: the same policy, the glossary (AA.1000), a policy one cited text names by
number, or two policies of the same program. Otherwise the element is not met and
flagged, so citations from unrelated policies are never stitched into a "met"."""
from conftest import clause

from verdict import check, unrelated

HOSPICE = clause("GG.1503:II.F.3", "CalOptima Health shall not require prior authorization for "
                 "Routine Home Care. A Hospice Provider shall provide documentation to support these "
                 "levels of care.")
HOSPICE_PROC = clause("GG.1503:III.B", "CalOptima Health shall notify the Member in writing of the "
                      "decision, in accordance with CalOptima Health Policy GG.1507: Notification "
                      "Requirements.")
NOTICES = clause("GG.1507:III.A", "Notices shall be sent within two (2) working days of the decision.")
GRIEVANCE = clause("HH.1102:III.C", "CalOptima Health shall resolve each Grievance within thirty (30) "
                   "calendar days.")
FRAUD = clause("HH.1105:III.E.4", "CalOptima Health shall conduct data validation reviews of all "
               "affiliated documentation related to the claims.")
ECM_A = clause("GG.1354:III.F", "CalOptima Health shall authorize ECM within five (5) working days.",
               title="Enhanced Care Management Eligibility")
ECM_B = clause("GG.1356:III.E", "The ECM Provider shall notify the Member of the authorization.",
               title="ECM Provider Responsibilities")
GLOSSARY_DEF = {"id": "AA.1000:def:Working Day", "definition": "Monday through Friday, excluding "
                "State holidays.", "policy": "AA.1000", "title": "Glossary", "pages": [70, 70]}
ALL = [HOSPICE, HOSPICE_PROC, NOTICES, GRIEVANCE, FRAUD, ECM_A, ECM_B]


def cit(c, quote):
    return {"clause_id": c["id"], "quote": quote}


def el(text, status, citations=(), **kw):
    return {"element": text, "status": status, "citations": list(citations), "note": "n",
            "general": False, **kw}


def lenient(elements, split_problem=""):
    return {"verdict": "covered", "explanation": "test", "elements": elements,
            "split_problem": split_problem, "look_in": []}


def test_two_quotes_from_the_same_policy_are_met():
    out = check(lenient([el("x", "met", [cit(HOSPICE, "shall not require prior authorization"),
                                         cit(HOSPICE_PROC, "notify the Member in writing")])]), ALL)
    e = out["elements"][0]
    assert e["status"] == "met" and e["quote_verified"] is True
    assert [c["policy"] for c in e["citations"]] == ["GG.1503", "GG.1503"]
    assert len(out["citations"]) == 2 and out["combined"] == 1
    assert out["verdict"] == "covered"


def test_unrelated_policies_are_not_stitched_into_met():
    out = check(lenient([el("hospice notice within 30 days", "met",
                            [cit(HOSPICE_PROC, "notify the Member in writing"),
                             cit(GRIEVANCE, "within thirty (30) calendar days")])]), ALL)
    e = out["elements"][0]
    assert (e["claimed_status"], e["status"]) == ("met", "not_met")
    assert e["unrelated"] is True
    assert e["note"].startswith("combined from unrelated policies (GG.1503 + HH.1102)")
    assert out["verdict"] == "not_covered" and out["unrelated_blocked"] == 1


def test_hospice_plus_plan_wide_fraud_policy_is_blocked():
    # Questionnaire Q7: GG.1503 never names HH.1105, and HH.1105 never names hospice.
    out = check(lenient([el("review documentation to avoid FWA", "met",
                            [cit(HOSPICE, "shall provide documentation"),
                             cit(FRAUD, "data validation reviews")])]), ALL)
    assert out["elements"][0]["status"] == "not_met" and out["elements"][0]["unrelated"]


def test_one_general_clause_alone_is_still_allowed():
    out = check(lenient([el("review documentation to avoid FWA", "met",
                            [cit(FRAUD, "data validation reviews of all affiliated documentation")],
                            general=True)]), ALL)
    assert out["elements"][0]["status"] == "met" and out["general_only"]


def test_a_policy_named_by_number_in_a_cited_clause_is_related():
    out = check(lenient([el("notify within 2 working days", "met",
                            [cit(HOSPICE_PROC, "in accordance with CalOptima Health Policy GG.1507"),
                             cit(NOTICES, "within two (2) working days")])]), ALL)
    assert out["elements"][0]["status"] == "met"


def test_two_policies_of_the_same_program_are_related():
    out = check(lenient([el("authorize and notify", "met",
                            [cit(ECM_A, "shall authorize ECM"), cit(ECM_B, "notify the Member")])]), ALL)
    assert out["elements"][0]["status"] == "met"


def test_the_glossary_is_related_to_every_policy():
    out = check(lenient([el("5 working days", "met",
                            [cit(ECM_A, "within five (5) working days"),
                             cit(GLOSSARY_DEF, "Monday through Friday")])]), ALL, defs=[GLOSSARY_DEF])
    assert out["elements"][0]["status"] == "met"


def test_one_bad_quote_fails_the_whole_element():
    out = check(lenient([el("x", "met", [cit(HOSPICE, "shall not require prior authorization"),
                                         cit(HOSPICE_PROC, "words that are not there")])]), ALL)
    e = out["elements"][0]
    assert e["status"] == "not_met" and e["note"].startswith("quote not found")
    assert out["citations"] == []


def test_more_than_three_citations_is_not_met():
    q = cit(HOSPICE, "Routine Home Care")
    out = check(lenient([el("x", "met", [q, q, q, q])]), ALL)
    assert out["elements"][0]["note"].startswith("more than 3 citations")


def test_met_without_citations_is_not_met():
    out = check(lenient([el("x", "met", [])]), ALL)
    assert out["elements"][0]["note"].startswith("no citation given")


def test_a_detail_from_an_unrelated_policy_is_not_met():
    stored = [{"text": "notify the member", "role": "demand", "of": 0},
              {"text": "within 30 days", "role": "detail", "of": 1}]
    out = check(lenient([el("notify the member", "met", [cit(HOSPICE_PROC, "notify the Member in writing")]),
                         el("within 30 days", "met", [cit(GRIEVANCE, "within thirty (30) calendar days")])]),
                ALL, stored_elements=stored)
    detail = out["elements"][1]
    assert detail["status"] == "not_met" and detail["unrelated"] is True
    assert "(with element 1)" in detail["note"]
    assert out["verdict"] == "partial"


def test_a_detail_from_a_referenced_policy_is_met():
    stored = [{"text": "notify the member", "role": "demand", "of": 0},
              {"text": "within 2 working days", "role": "detail", "of": 1}]
    out = check(lenient([el("notify the member", "met",
                            [cit(HOSPICE_PROC, "in accordance with CalOptima Health Policy GG.1507")]),
                         el("within 2 working days", "met", [cit(NOTICES, "within two (2) working days")])]),
                ALL, stored_elements=stored)
    assert [e["status"] for e in out["elements"]] == ["met", "met"]


def test_a_reported_split_problem_turns_off_the_follows_rule():
    stored = [{"text": "a", "role": "demand", "of": 0}, {"text": "b", "role": "follows", "of": 1}]
    els = [el("a", "met", [cit(HOSPICE, "Routine Home Care")]), el("b", "not_met")]
    ok = check(lenient(els), ALL, stored_elements=stored)
    flagged = check(lenient(els, "alternatives joined by or were split"), ALL, stored_elements=stored)
    assert ok["elements"][1]["status"] == "met"
    assert flagged["elements"][1]["status"] == "not_met"
    assert flagged["split_problem"] == "alternatives joined by or were split"


def test_unrelated_reports_nothing_for_a_single_policy():
    assert unrelated([{"policy": "GG.1503", "title": "t", "_text": ""}] * 2) == ""
