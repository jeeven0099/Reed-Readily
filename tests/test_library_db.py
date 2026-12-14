"""The policy library in the main database (readily/library_db.py): what goes in comes back out
exactly, a new version is a new row that supersedes the old one, a retired policy leaves the
library, and the glossary Reed reads is built from each policy's own entries.

Needs a disposable Postgres: set READILY_TEST_DSN (never the live database). Each test builds
the schema in a scratch schema of its own and drops it afterwards. Skipped when the variable is unset.
"""
import os
import sys
import uuid
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import db  # noqa: E402
import library_db as L  # noqa: E402

DSN = os.environ.get("READILY_TEST_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
MODEL = "test/model"

if DSN:
    import psycopg
    from psycopg import errors


@pytest.fixture
def conn():
    name = f"t_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(DSN, autocommit=True) as c:
        db.migrate(c, db.STORES["main"].folder, name)
        c.execute(f"SET search_path TO {name}, public")
        yield c
        c.execute(f"DROP SCHEMA IF EXISTS {name} CASCADE")


def policy(code, revised="2025-01-01", **kw):
    return {"policy": code, "title": f"{code} title", "department": "Medical Management", "section": "LTSS",
            "effective": "2024-07-01", "revised": revised, "ceo_approval": None, "applies": ["Medi-Cal"],
            "applies_found": True, "file": f"{code}.pdf", "folder": code[:2], "pages": 3,
            "sections": ["POLICY"], "purpose": "why", "outline": [{"label": "I"}], "attachments": [],
            "references": ["APL 25-008"], "apls_cited": ["APL 25-008"], "policies_cited": [],
            "revision_history": [{"date": "2024-07-01"}], "in_scope": True, "odd": {"nested": [1, 2]}, **kw}


def chunk(code, label, text, **kw):
    return {"id": f"{code}:{label}", "policy": code, "label": label, "section": "POLICY", "kind": "clause",
            "text": text, "context_text": f"{code} {label}: {text}", "page_start": 1, "page_end": 2,
            "page_map": [[0, 1], [10, 2]], "words": len(text.split()), "policies_cited": ["GG.1500"],
            "apls_cited": [], **kw}


def term(code, t, d, page=3, apls=()):
    return {"id": f"{code}:GLOSSARY:{t}", "policy": code, "kind": "definition", "section": "GLOSSARY",
            "text": f"{t}: {d}", "page_start": page, "page_end": page, "apls_cited": list(apls)}


def vecs(n, seed):
    v = np.random.default_rng(seed).standard_normal((n, 4)).astype(np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def add(conn, row, pieces, seed=0, **kw):
    n = sum(p["kind"] != "definition" for p in pieces)
    return L.add_policy(conn, row, pieces, model=MODEL, summary=(f"about {row['policy']}", vecs(1, seed + 99)[0]),
                        clause_vecs=vecs(n, seed), added_by="alex", **kw)


def expected(row, pieces, defines):
    """The row as load gives it back: with its piece count and the glossary ids it defines."""
    return {**row, "n_chunks": len(pieces), "defines": defines}


def test_round_trip(conn):
    # inserted out of code order; files sort by code: GG.1503 < GG.1503a < HH.1000
    b = (policy("GG.1503a"), [chunk("GG.1503a", "III.A", "b one"), chunk("GG.1503a", "III.B", "b two", table=True)])
    a = (policy("GG.1503"), [chunk("GG.1503", "III.B", "a two"), chunk("GG.1503", "III.A", "a one")])
    c = (policy("HH.1000", ceo_approval="2024-09-24"), [])
    report = {"warnings": ["no POLICY/PROCEDURE section"], "coverage": None}
    grid = [{"label": "III.B(table)", "page": 2, "header": ["a"], "rows": [["1"]], "pieces": []}]
    for i, (row, ch) in enumerate((b, a, c)):
        add(conn, row, ch, seed=i, split_report=report if row is c[0] else None,
            tables=grid if row is b[0] else None)

    lib = L.load(conn)
    assert lib.policies == [expected(a[0], a[1], []), expected(b[0], b[1], []), expected(c[0], [], [])]
    assert lib.chunks == a[1] + b[1]                       # document order kept, not label order
    assert lib.reports == {"GG.1503": {}, "GG.1503a": {}, "HH.1000": report}
    assert lib.tables == {"GG.1503a": grid}
    got = L.get_vectors(conn, MODEL, lib.chunk_shas)
    assert np.allclose(got, np.vstack([vecs(2, 1), vecs(2, 0)]))
    assert np.allclose(L.get_vectors(conn, MODEL, lib.summary_shas), np.vstack([vecs(1, 100), vecs(1, 99), vecs(1, 101)]))
    assert set(L.current_clause_ids(conn)) == {x["id"] for x in a[1] + b[1]}


def test_each_version_is_a_row_and_old_clauses_stay(conn):
    v1 = add(conn, policy("GG.1503"), [chunk("GG.1503", "III.A", "old text"), term("GG.1503", "Hospice", "old")])
    old_clause = L.current_clause_ids(conn)["GG.1503:III.A"]
    v2 = add(conn, policy("GG.1503", revised="2026-01-01"),
             [chunk("GG.1503", "III.A", "new text"), term("GG.1503", "Hospice", "new")], seed=5)

    lib = L.load(conn)
    assert [p["revised"] for p in lib.policies] == ["2026-01-01"]
    assert [x["text"] for x in lib.chunks] == ["new text"]
    assert [d["definition"] for d in lib.definitions] == ["new"]
    assert L.current_clause_ids(conn)["GG.1503:III.A"] != old_clause
    rows = {r[0]: r[1:] for r in conn.execute("SELECT id, code, version, status FROM policies")}
    assert rows == {v1: ("GG.1503", 1, "superseded"), v2: ("GG.1503", 2, "current")}
    assert conn.execute("SELECT text FROM policy_clauses WHERE id = %s", [old_clause]).fetchone()[0] == "old text"
    assert conn.execute("SELECT definition FROM policy_glossary WHERE policy_id = %s", [v1]).fetchone()[0] == "old"


def test_one_current_row_per_policy(conn):
    add(conn, policy("GG.1503"), [])
    with pytest.raises(errors.UniqueViolation):
        conn.execute("""INSERT INTO policies (code, version, status, folder, title, applies_found, in_scope,
                                              pages, file_name, added_by)
                        VALUES ('GG.1503', 9, 'current', 'GG', 't', true, true, 1, 'f.pdf', 'alex')""")
    with pytest.raises(errors.CheckViolation):
        add(conn, policy("not a code"), [])


def test_retired_policy_leaves_the_library(conn):
    add(conn, policy("GG.1503"), [chunk("GG.1503", "III.A", "x"), term("GG.1503", "Hospice", "care")])
    add(conn, policy("GG.1504"), [chunk("GG.1504", "III.A", "y")], seed=1)
    assert L.retire_policy(conn, "GG.1503") is not None
    assert L.retire_policy(conn, "GG.1503") is None
    lib = L.load(conn)
    assert [p["policy"] for p in lib.policies] == ["GG.1504"]
    assert [x["id"] for x in lib.chunks] == ["GG.1504:III.A"]
    assert lib.definitions == []


def test_glossary_is_merged_from_each_policys_entries(conn):
    # the same wording in two policies is one entry used by both; a second wording gets its own id
    add(conn, policy("GG.1503"), [chunk("GG.1503", "III.A", "x"), term("GG.1503", "Hospice", "end of life care", 15),
                                  term("GG.1503", "Member", "an enrollee", 16, ["APL 25-008"])])
    add(conn, policy("GG.1504"), [term("GG.1504", "Hospice", "End of life care.", 4),
                                  term("GG.1504", "Member", "a person enrolled", 4)])
    lib = L.load(conn)
    by = {d["id"]: d for d in lib.definitions}
    assert by["DEF:hospice"]["used_by"] == [{"policy": "GG.1503", "page_start": 15, "page_end": 15},
                                            {"policy": "GG.1504", "page_start": 4, "page_end": 4}]
    assert [by["DEF:member#1"]["definition"], by["DEF:member#2"]["definition"]] == ["a person enrolled", "an enrollee"]
    assert by["DEF:member#2"]["apls_cited"] == ["APL 25-008"]
    assert {p["policy"]: p["defines"] for p in lib.policies} == {"GG.1503": ["DEF:hospice", "DEF:member#2"],
                                                                 "GG.1504": ["DEF:hospice", "DEF:member#1"]}
    assert [p["n_chunks"] for p in lib.policies] == [3, 2]
    sha = conn.execute("SELECT embed_sha FROM policy_glossary WHERE term = 'Hospice' ORDER BY id").fetchone()[0]
    assert sha == L.text_sha("Hospice: end of life care")


def test_glossary_ids_do_not_depend_on_insertion_order(conn):
    # two wordings of one term, each used by one policy: which is #1 is decided by the wording
    add(conn, policy("GG.1504"), [term("GG.1504", "Member", "b wording")])
    add(conn, policy("GG.1503"), [term("GG.1503", "Member", "a wording")])
    assert {d["id"]: d["definition"] for d in L.load(conn).definitions} == {"DEF:member#1": "a wording",
                                                                           "DEF:member#2": "b wording"}


def test_same_text_is_embedded_once(conn):
    add(conn, policy("GG.1503"), [chunk("GG.1503", "III.A", "same")])
    first = L.get_vectors(conn, MODEL, L.load(conn).chunk_shas)
    add(conn, policy("GG.1503", revised="2026-01-01"), [chunk("GG.1503", "III.A", "same")], seed=3)
    assert conn.execute("SELECT count(*) FROM embeddings WHERE text = %s",
                        ["GG.1503 III.A: same"]).fetchone()[0] == 1
    assert np.allclose(L.get_vectors(conn, MODEL, L.load(conn).chunk_shas), first)


def test_text_sha_matches_the_database(conn):
    t = "Hospice — “end of life” care"
    assert conn.execute("SELECT text_sha(%s)", [t]).fetchone()[0] == L.text_sha(t)
