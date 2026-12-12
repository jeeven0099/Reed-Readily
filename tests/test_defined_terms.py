"""Defined terms (readily/defined_terms.py): which terms a clause uses, and which
definition Reed is shown. The clause's own policy wins; a term it does not define
falls back to the Medi-Cal Glossary of Terms (AA.1000)."""
import json

import pytest

from conftest import ROOT
from defined_terms import DefinedTerms

GLOSSARY_TERMS = {
    "g_hospice": "Hospice Care",
    "g_member": "Member",
    "g_network": "Network",
    "g_health_network": "Health Network",
    "g_assignment": "Assignment (Pharmacy)",
    "g_dhcs": "Department of Health Care Services (DHCS)",
    "g_contract": "Contract with the Department of Health Care Services (DHCS)",
    "g_ecm": "Enhanced Care Management (ECM)",
    "g_state": "State",
}


def _definition(did, term, policy):
    return {"id": did, "term": term, "definition": f"{term} as defined by {policy}.",
            "used_by": [{"policy": policy, "page_start": 2, "page_end": 2}]}


@pytest.fixture(scope="module")
def terms(tmp_path_factory):
    d = tmp_path_factory.mktemp("policies")
    defs = [_definition(k, t, "AA.1000") for k, t in GLOSSARY_TERMS.items()]
    defs.append(_definition("own_hospice", "Hospice Care", "GG.1503"))
    policies = [{"policy": "AA.1000", "title": "Medi-Cal Glossary of Terms", "defines": list(GLOSSARY_TERMS)},
                {"policy": "GG.1503", "title": "Hospice", "defines": ["own_hospice"]},
                {"policy": "GG.9999", "title": "Defines nothing", "defines": []}]
    for name, rows in (("definitions.jsonl", defs), ("policies.jsonl", policies)):
        (d / name).write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return DefinedTerms(d)


def found(terms, policy, text, also=""):
    return {f["term"]: f for f in terms.find(policy, text, also=also)}


def test_own_policy_definition_wins(terms):
    f = found(terms, "GG.1503", "Hospice Care is covered.")
    assert f["Hospice Care"]["source"] == "own"
    assert f["Hospice Care"]["policy"] == "GG.1503"
    assert f["Hospice Care"]["definition"] == "Hospice Care as defined by GG.1503."


def test_glossary_is_the_fallback(terms):
    f = found(terms, "GG.9999", "Hospice Care is covered.")
    assert f["Hospice Care"]["source"] == "glossary"
    assert f["Hospice Care"]["policy"] == "AA.1000"


def test_plural_matches(terms):
    assert "Member" in found(terms, "GG.9999", "All Members are notified.")


def test_one_word_terms_match_only_as_written(terms):
    assert "Member" not in found(terms, "GG.9999", "a member of staff")
    assert "State" not in found(terms, "GG.9999", "state the reason", also="state the reason")


def test_longer_term_wins_over_the_word_inside_it(terms):
    f = found(terms, "GG.9999", "Each Health Network shall report.")
    assert "Health Network" in f
    assert "Network" not in f


def test_qualified_term_needs_its_qualifier(terms):
    assert "Assignment (Pharmacy)" not in found(terms, "GG.9999", "Assignment of a provider.")
    assert "Assignment (Pharmacy)" in found(terms, "GG.9999", "Assignment (Pharmacy) rules apply.")


def test_long_name_without_its_acronym_matches(terms):
    assert "Enhanced Care Management (ECM)" in found(terms, "GG.9999", "Enhanced Care Management is a benefit.")


def test_bare_acronym_brings_only_the_term_it_names(terms):
    f = found(terms, "GG.9999", "Reports go to DHCS.")
    assert "Department of Health Care Services (DHCS)" in f
    assert "Contract with the Department of Health Care Services (DHCS)" not in f


def test_requirement_terms_match_in_any_case_and_are_marked(terms):
    f = found(terms, "GG.9999", "No defined terms here.", also="Does the plan cover hospice care?")
    assert f["Hospice Care"]["in_also"] is True


def test_no_terms_no_definitions(terms):
    assert terms.find("GG.9999", "nothing defined is used in this sentence") == []


def test_real_library_gg1503_uses_its_own_hospice_definition():
    real = DefinedTerms(ROOT / "data" / "policies")
    f = {d["term"]: d for d in real.find("GG.1503", "Hospice Care services shall be covered for the Member.")}
    hospice = next(d for t, d in f.items() if t.startswith("Hospice Care"))
    assert hospice["source"] == "own" and hospice["policy"] == "GG.1503"
    member = next(d for t, d in f.items() if t.startswith("Member"))
    assert member["policy"] in ("GG.1503", "AA.1000")
