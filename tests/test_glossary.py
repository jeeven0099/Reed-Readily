"""The merged glossary (split_policies.merge_definitions): one entry per distinct (term, wording),
each with an id of its own, and the round trip the app uses when one policy changes."""
from split_policies import defines_of, expand_definitions, merge_definitions


def piece(policy, term, wording, page=1):
    return {"kind": "definition", "policy": policy, "text": f"{term}: {wording}", "page_start": page,
            "page_end": page, "apls_cited": []}


def test_terms_that_differ_only_in_punctuation_get_ids_of_their_own():
    # both slug to board-certification-certified; before, both got that id and a lookup by id
    # gave one policy the other's wording
    _, defs = merge_definitions([piece("GG.1001", "Board Certification/ Certified", "by one of the ABMS boards"),
                                 piece("GG.1002", "Board Certification/Certified", "by the ABMS or the AOA")])
    assert len({d["id"] for d in defs}) == 2
    assert {d["id"] for d in defs} == {"DEF:board-certification-certified#1", "DEF:board-certification-certified#2"}
    by_id = {d["id"]: d for d in defs}
    own = defines_of(defs)
    assert by_id[own["GG.1001"][0]]["definition"] == "by one of the ABMS boards"
    assert by_id[own["GG.1002"][0]]["definition"] == "by the ABMS or the AOA"


def test_same_term_same_wording_is_one_entry_used_by_both():
    _, defs = merge_definitions([piece("GG.1001", "Member", "a person enrolled."),
                                 piece("GG.1002", "Member ", "a person  enrolled")])
    assert [d["id"] for d in defs] == ["DEF:member"]
    assert [u["policy"] for u in defs[0]["used_by"]] == ["GG.1001", "GG.1002"]


def test_wordings_of_one_term_are_numbered_and_counted():
    _, defs = merge_definitions([piece("GG.1001", "Abuse", "harm"), piece("GG.1002", "Abuse", "neglect"),
                                 piece("GG.1003", "Abuse", "harm")])
    assert [(d["id"], d["definition"], d["wordings_of_term"]) for d in defs] == [
        ("DEF:abuse#1", "harm", 2), ("DEF:abuse#2", "neglect", 2)]


def test_expand_then_merge_gives_the_glossary_back():
    pieces = [piece("GG.1001", "Abuse", "harm", 3), piece("GG.1002", "Abuse", "neglect"),
              piece("GG.1003", "Abuse", "harm", 5), piece("GG.1002", "Hospice", "end of life care")]
    _, defs = merge_definitions(pieces)
    assert merge_definitions(expand_definitions(defs))[1] == defs
    _, without = merge_definitions(expand_definitions(defs, drop="GG.1002"))
    assert [(d["id"], [u["policy"] for u in d["used_by"]]) for d in without] == [("DEF:abuse", ["GG.1001", "GG.1003"])]
