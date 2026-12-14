"""Uploading a P&P into the main database (readily/policy_ingest.py): a real P&P goes in and
comes back out exactly as the splitter read it; a new upload of the same policy is a new
version that reuses the stored vectors; retiring takes it out of the library; an upload that is
not a Medi-Cal P&P, or a write that fails part way, leaves the database as it was.

Needs a disposable Postgres: set READILY_TEST_DSN (never the live database). Each test builds
the schema in a scratch schema of its own and drops it afterwards. Skipped when the variable is unset.
"""
import hashlib
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import db  # noqa: E402
import library_db as L  # noqa: E402
import policy_ingest as P  # noqa: E402
from build_index import policy_summary  # noqa: E402
from split_policies import defines_of, merge_definitions  # noqa: E402

DSN = os.environ.get("READILY_TEST_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
GG1503 = Path(__file__).resolve().parent / "fixtures" / "GG.1503_CEO20240924_v20240901.pdf"
MODEL = "test/model"

if DSN:
    import psycopg


@pytest.fixture
def conn():
    name = f"t_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(DSN, autocommit=True) as c:
        db.migrate(c, db.STORES["main"].folder, name)
        c.execute(f"SET search_path TO {name}, public")
        yield c
        c.execute(f"DROP SCHEMA IF EXISTS {name} CASCADE")


class FakeEmbedder:
    """A vector per text derived from its hash; remembers every text it was asked for."""
    def __init__(self):
        self.seen: list[str] = []

    def __call__(self, texts):
        self.seen += texts
        return np.vstack([vec(t) for t in texts])


def vec(text):
    v = np.random.default_rng(int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)).standard_normal(8)
    return (v / np.linalg.norm(v)).astype(np.float32)


@pytest.fixture(scope="module")
def gg1503():
    return P.split_upload(GG1503)


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_a_new_policy_comes_back_as_the_splitter_read_it(conn, gg1503):
    embed = FakeEmbedder()
    done = P.apply(conn, gg1503, embed=embed, by="alex", note="first upload", model=MODEL)
    s = gg1503
    assert (done["action"], done["version"], done["policy"]) == ("added", 1, "GG.1503")
    assert done["new"]["clauses"] == len(s.evidence) and done["new"]["definitions"] == len(s.definitions)

    lib = L.load(conn)
    defs = merge_definitions(s.chunks)[1]
    assert lib.policies == [{**s.policy, "n_chunks": len(s.chunks), "defines": defines_of(defs).get("GG.1503", [])}]
    assert lib.chunks == s.evidence
    assert lib.definitions == defs
    assert lib.tables == ({"GG.1503": s.diag["tables"]} if s.diag.get("tables") else {})
    assert lib.reports == {"GG.1503": {k: v for k, v in s.diag.items() if k != "tables"}}
    assert conn.execute("SELECT file_sha256 FROM policies").fetchone()[0] == hashlib.sha256(GG1503.read_bytes()).hexdigest()

    # the vectors are the embedder's, for exactly the texts build_index embeds
    texts = [c["context_text"] for c in s.evidence]
    assert np.allclose(L.get_vectors(conn, MODEL, lib.chunk_shas), np.vstack([vec(t) for t in texts]))
    assert np.allclose(L.get_vectors(conn, MODEL, lib.summary_shas), vec(policy_summary(s.policy))[None])
    # ... and the glossary's "term: definition", what the vector database searches definitions by
    terms = [f"{t}: {d}" for t, d in map(L.glossary_entry, s.definitions)]
    assert terms and conn.execute(
        "SELECT count(*) FROM policy_glossary g WHERE NOT EXISTS "
        "(SELECT 1 FROM embeddings e WHERE e.text_sha = g.embed_sha)").fetchone()[0] == 0
    assert sorted(set(embed.seen)) == sorted(set(texts + [policy_summary(s.policy)] + terms))

    j = conn.execute("SELECT by, tab, policy_id, item, action, detail FROM journal").fetchall()
    assert len(j) == 1 and j[0][:5] == ("alex", "policies", done["policy_id"], "GG.1503", "added")
    assert j[0][5]["note"] == "first upload" and j[0][5]["old"] is None
    assert conn.execute("SELECT topic, payload FROM outbox").fetchall() == [
        ("index_version", {"policy_id": done["policy_id"], "code": "GG.1503", "replaces": None})]


def test_preview_changes_nothing_and_compares_with_the_current_version(conn, gg1503):
    first = P.preview(conn, gg1503)
    assert first["action"] == "add" and first["current"] is None and first["diff"] is None
    assert count(conn, "policies") == 0 and count(conn, "journal") == 0

    P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    again = P.preview(conn, gg1503)
    assert again["action"] == "replace" and again["identical"] and not again["older"] and again["same_file"]
    assert again["current"]["version"] == 1 and again["current"]["clauses"] == len(gg1503.evidence)
    assert again["diff"]["same"] == len({c["label"] for c in gg1503.evidence})


def test_a_new_upload_is_a_new_version_and_reuses_stored_vectors(conn, gg1503):
    first = P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    old_clauses = count(conn, "policy_clauses")

    # the same policy with one clause reworded
    pol = json.loads(json.dumps(gg1503.policy))
    pol["revised"] = "2026-01-15"
    chunks = json.loads(json.dumps(gg1503.chunks))
    c = next(c for c in chunks if c["kind"] == "clause")
    c["text"] += " Updated."
    c["context_text"] += " Updated."
    up = P.Split(pol, chunks, gg1503.diag, "0" * 64)

    embed = FakeEmbedder()
    done = P.apply(conn, up, embed=embed, by="alex", model=MODEL)
    assert (done["action"], done["version"]) == ("replaced", 2)
    assert done["old"]["version"] == 1 and done["clauses"] == {"added": 0, "removed": 0, "changed": 1}
    # only the reworded clause and the new summary (its revised date is not in it, so it is reused) are embedded
    assert embed.seen == [c["context_text"]]
    assert done["embedded"] == 1

    rows = conn.execute("SELECT id, version, status FROM policies ORDER BY version").fetchall()
    assert rows == [(first["policy_id"], 1, "superseded"), (done["policy_id"], 2, "current")]
    assert count(conn, "policy_clauses") == 2 * old_clauses          # the old version's text stays for old verdicts
    lib = L.load(conn)
    assert [p["revised"] for p in lib.policies] == ["2026-01-15"]
    assert lib.chunks == [x for x in chunks if x["kind"] != "definition"]
    assert [t for (t,) in conn.execute("SELECT topic FROM outbox ORDER BY id")] == ["index_version"] * 2
    assert conn.execute("SELECT payload FROM outbox ORDER BY id DESC LIMIT 1").fetchone()[0]["replaces"] == first["policy_id"]


def test_the_file_already_current_is_refused(conn, gg1503):
    P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    before = {t: count(conn, t) for t in ("policies", "policy_clauses", "journal", "outbox")}
    embed = FakeEmbedder()
    with pytest.raises(P.Refused, match=r"already version 1 of GG\.1503"):
        P.apply(conn, gg1503, embed=embed, by="alex", model=MODEL)
    assert {t: count(conn, t) for t in before} == before and embed.seen == []


def reworded(gg1503, label):
    """gg1503 with the clause numbered label reworded, as a new file."""
    chunks = json.loads(json.dumps(gg1503.chunks))
    c = next(c for c in chunks if c["kind"] != "definition" and c["label"] == label)
    c["text"] += " Updated."
    c["context_text"] += " Updated."
    return P.Split(json.loads(json.dumps(gg1503.policy)), chunks, gg1503.diag, "1" * 64)


def test_a_revision_moves_what_is_unchanged_and_flags_what_changed(conn, gg1503):
    first = P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    labels = [c["label"] for c in gg1503.evidence]
    ids = dict(conn.execute("SELECT label, id FROM policy_clauses WHERE policy_id = %s", [first["policy_id"]]).fetchall())
    term = conn.execute("SELECT id FROM policy_glossary WHERE policy_id = %s ORDER BY ord LIMIT 1",
                        [first["policy_id"]]).fetchone()[0]
    qn = conn.execute("""INSERT INTO questionnaires (code, version, status, title, added_by)
                         VALUES ('q', 1, 'current', 't', 'import') RETURNING id""").fetchone()[0]

    def ask(n, clause_ids, glossary_ids=()):
        return conn.execute("""INSERT INTO questionnaire_questions (questionnaire_id, n, text, reed_answer, reed_verdict,
                                   reed_explanation, clause_ids, glossary_ids, answered_at, model)
                               VALUES (%s, %s, 'Q?', 'Yes', 'covered', 'x', %s, %s, now(), 'm') RETURNING id""",
                            [qn, n, clause_ids, list(glossary_ids)]).fetchone()[0]
    keep = ask(1, [ids[labels[0]]], [term])
    hit = ask(2, [ids[labels[0]], ids[labels[1]]])
    up = reworded(gg1503, labels[1])
    assert P.preview(conn, up)["rechecks"] == {"moved": 1, "flagged": 1}
    done = P.apply(conn, up, embed=FakeEmbedder(), by="alex", model=MODEL)
    assert done["rechecks"] == {"moved": 1, "flagged": 1}
    new = dict(conn.execute("SELECT label, id FROM policy_clauses WHERE policy_id = %s", [done["policy_id"]]).fetchall())
    rows = dict((i, (c, f)) for i, c, f in conn.execute("SELECT id, clause_ids, needs_recheck FROM questionnaire_questions"))
    assert rows[keep] == ([new[labels[0]]], False)
    assert rows[hit] == ([new[labels[0]], ids[labels[1]]], True)
    assert P.preview(conn, gg1503)["rechecks"] == {"moved": 2, "flagged": 0}   # both cite an unchanged clause of v2
    assert P.retire(conn, "GG.1503", by="alex")["rechecks"] == {"moved": 0, "flagged": 2}


def test_retire_takes_the_policy_out_and_keeps_its_rows(conn, gg1503):
    added = P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    done = P.retire(conn, "GG.1503", by="alex", note="replaced by GG.1600")
    assert done["action"] == "retired" and done["policy_id"] == added["policy_id"]
    lib = L.load(conn)
    assert lib.policies == [] and lib.chunks == [] and lib.definitions == []
    assert conn.execute("SELECT status FROM policies").fetchall() == [("retired",)]
    assert count(conn, "policy_clauses") == len(gg1503.evidence)
    assert [r[0] for r in conn.execute("SELECT action FROM journal ORDER BY id")] == ["added", "retired"]
    assert conn.execute("SELECT topic, payload FROM outbox ORDER BY id DESC LIMIT 1").fetchone() == (
        "unindex_version", {"policy_id": added["policy_id"], "code": "GG.1503"})
    with pytest.raises(KeyError):
        P.retire(conn, "GG.1503", by="alex")

    # it can come back later, as a new version
    back = P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    assert back["version"] == 2 and back["action"] == "added"


def test_a_failed_write_leaves_nothing_behind(conn, gg1503, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("disk full")
    monkeypatch.setattr(P, "_journal", broken)
    with pytest.raises(RuntimeError):
        P.apply(conn, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
    for t in ("policies", "policy_clauses", "policy_glossary", "embeddings", "journal", "outbox"):
        assert count(conn, t) == 0, t


def test_uploads_the_library_cannot_hold_are_refused(gg1503, monkeypatch, tmp_path):
    pdf = tmp_path / "GG.1503_copy.pdf"
    shutil.copy(GG1503, pdf)

    monkeypatch.setattr(P, "applies_medi_cal", lambda p: False)
    with pytest.raises(P.Refused, match=r"GG\.1503 is not marked as applying to Medi-Cal"):
        P.split_upload(pdf)
    monkeypatch.undo()

    def no_policy_number(p):
        pol, ch, dg = gg1503.policy.copy(), gg1503.chunks, gg1503.diag
        pol["policy"] = None
        return pol, ch, dg
    monkeypatch.setattr(P, "split_policy", no_policy_number)
    with pytest.raises(P.Refused, match="No policy number"):
        P.split_upload(pdf)

    monkeypatch.setattr(P, "split_policy", lambda p: (gg1503.policy.copy(), gg1503.definitions, gg1503.diag))
    with pytest.raises(P.Refused, match="No Policy or Procedure section"):
        P.split_upload(pdf)

    def unreadable(p):
        raise ValueError("bad xref")
    monkeypatch.setattr(P, "split_policy", unreadable)
    with pytest.raises(P.Refused, match=r"Could not read this PDF as a CalOptima Health P&P \(ValueError\)"):
        P.split_upload(pdf)


def test_the_upload_keeps_its_file_name_and_folder(gg1503):
    assert gg1503.policy["folder"] == "GG" and gg1503.policy["file"] == GG1503.name
    assert P.split_upload(GG1503, "GG.1503_v2.pdf").policy["file"] == "GG.1503_v2.pdf"


def test_ingestion_needs_only_the_policy_library_tables(gg1503):
    # Supabase is set up with 0001 alone until the guide and questionnaire tables are ready
    name = f"t_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(DSN, autocommit=True) as c:
        try:
            db.migrate(c, db.STORES["main"].folder, name, upto=1)
            c.execute(f"SET search_path TO {name}, public")
            first = P.preview(c, gg1503)
            assert first["action"] == "add" and first["rechecks"] == {"moved": 0, "flagged": 0}
            P.apply(c, gg1503, embed=FakeEmbedder(), by="alex", model=MODEL)
            again = P.preview(c, gg1503)
            assert again["identical"] and again["rechecks"] == {"moved": 0, "flagged": 0}
            P.retire(c, "GG.1503", by="alex")
            assert L.load(c).policies == []
        finally:
            c.execute(f"DROP SCHEMA IF EXISTS {name} CASCADE")
