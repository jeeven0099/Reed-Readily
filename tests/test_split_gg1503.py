"""Policy splitting (readily/split_policies.py) on GG.1503, the hospice policy behind
most of the questionnaire. The fixture is the public PDF; the expected pieces are the
ones committed in data/policies/chunks.jsonl, so any change to the splitter that
would change the library shows up here."""
import json
import re

import pytest

from conftest import FIXTURES, ROOT
from split_policies import split_policy, text_sha

PDF = FIXTURES / "GG.1503_CEO20240924_v20240901.pdf"


@pytest.fixture(scope="module")
def split():
    policy, chunks, diag = split_policy(PDF)
    return policy, chunks, diag


def test_header(split):
    policy, _, diag = split
    assert policy["policy"] == "GG.1503"
    assert policy["title"] == "CalOptima Health Hospice Coverage, Notification and Validation Requirements"
    assert "Medi-Cal" in policy["applies"]
    assert diag["warnings"] == []


def test_every_body_word_lands_in_a_piece(split):
    _, _, diag = split
    assert 0.98 <= diag["coverage"] <= 1.05
    assert diag["long_clauses"] == 0


def test_matches_the_committed_library(split):
    _, chunks, _ = split
    with open(ROOT / "data" / "policies" / "chunks.jsonl", encoding="utf-8") as f:
        committed = [json.loads(line) for line in f]
    committed = {c["id"]: c for c in committed if c["policy"] == "GG.1503"}
    pieces = {c["id"]: c for c in chunks if c["kind"] != "definition"}   # definitions go to definitions.jsonl
    assert pieces.keys() == committed.keys()
    for cid, c in pieces.items():
        for k in ("kind", "text", "page_start", "page_end", "section"):
            assert c[k] == committed[cid][k], f"{cid} {k}"


def test_level_of_care_table_is_one_piece_per_row(split):
    _, chunks, _ = split
    rows = sorted((c for c in chunks if re.search(r":II\.F\.3\.¶1\(table\)#\d$", c["id"])),
                  key=lambda c: c["id"])
    assert len(rows) == 5
    assert rows[0]["text"].startswith("Level of Care: Routine Home Care")
    assert "General Inpatient Care" in rows[3]["text"]
    assert all("Notification" in r["text"] for r in rows)


def test_definitions_are_split_out(split):
    _, chunks, _ = split
    terms = {c["id"].split(":", 2)[-1] for c in chunks if c["kind"] == "definition"}
    assert any(t.startswith("Hospice Care") for t in terms)
    assert len(terms) >= 20


def test_clause_ids_follow_the_outline(split):
    _, chunks, _ = split
    ids = [c["id"] for c in chunks if c["kind"] == "clause"]
    assert "GG.1503:II.A" in ids and "GG.1503:II.A.1" in ids
    assert all(re.match(r"GG\.1503:[IVX]+(\.|$)", i) for i in ids)


def test_level_of_care_table_keeps_its_grid(split):
    """The Policies tab draws a table as a grid: the cells are kept as the PDF has them,
    and each search piece says which rows it holds (short rows are merged into a neighbour)."""
    _, chunks, diag = split
    grid = next(t for t in diag["tables"] if t["label"] == "II.F.3.¶1(table)")
    assert grid["header"][0] == "Level of Care"
    assert any(c == "Routine Home Care" for c in grid["rows"][0])
    by_id = {c["id"]: c for c in chunks}
    held = [i for x in grid["pieces"] for i in x["rows"]]
    assert len(grid["pieces"]) == 5
    assert sorted(held) == list(range(len(grid["rows"])))      # every row is in exactly one piece
    for x in grid["pieces"]:
        assert x["sha"] == text_sha(by_id[x["id"]]["text"])
