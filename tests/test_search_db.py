"""The search database (db/search) and its indexer (readily/search_db.py): a rebuild indexes exactly the
current policy versions in main; the outbox keeps it in step, and applying it twice changes nothing;
check finds what differs; BM25 in SQL gives bm25s's scores; the SQL ranking is search.py's fusion; a
definition worded the same in several policies is one definition.

Needs a disposable Postgres with pgvector: set READILY_TEST_DSN (never the live database). Each test
builds the main and search schemas in scratch schemas and drops them afterwards. Skipped when the
variable is unset. Vectors come from a stand-in embedder (texts sharing words are close), never the model.
"""
import hashlib
from collections import Counter
import json
import os
import sys
import uuid
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import db  # noqa: E402
import library_db as L  # noqa: E402
import search_db as S  # noqa: E402
from search import KEYWORD_WEIGHT, POLICY_WEIGHT, RRF_K, DEPTH, rrf  # noqa: E402
from textnorm import tokens  # noqa: E402

DSN = os.environ.get("READILY_TEST_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
MODEL = S.MODEL

if DSN:
    import psycopg


def word_vec(word: str) -> np.ndarray:
    return np.random.default_rng(int(hashlib.sha256(word.encode()).hexdigest()[:8], 16)).standard_normal(1024)


def fake_embed(texts):
    """A unit vector per text: the sum of its tokens' random vectors, so shared words mean closeness."""
    out = []
    for t in texts:
        v = sum((word_vec(w) for w in tokens(t)), np.zeros(1024)) + 0.01 * word_vec("\0" + t)
        out.append(v / np.linalg.norm(v))
    return np.array(out, dtype=np.float32)


def pgvec(v) -> str:
    return "[" + ",".join(map(repr, np.asarray(v, dtype=np.float32).tolist())) + "]"


@pytest.fixture
def dbs():
    """(main, search): the main schema and the search schema, each in a scratch schema."""
    m_name, s_name = f"t_{uuid.uuid4().hex[:10]}", f"t_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(DSN, autocommit=True) as m, psycopg.connect(DSN, autocommit=True) as s:
        db.migrate(m, db.STORES["main"].folder, m_name)
        db.migrate(s, db.STORES["search"].folder, s_name)
        m.execute(f"SET search_path TO {m_name}, public")
        S.open_search(s, s_name)
        try:
            yield m, s
        finally:
            m.execute(f"DROP SCHEMA IF EXISTS {m_name} CASCADE")
            s.execute(f"DROP SCHEMA IF EXISTS {s_name} CASCADE")


# ---------------------------------------------------------------- main's rows
def add_policy(m, code, clauses, glossary=(), title="title", version=None):
    """A current policy version with its clauses (section, text) and glossary (term, definition);
    the previous version, if any, is superseded. Its summary gets a vector; the rest have none yet."""
    if version is None:
        version = m.execute("SELECT coalesce(max(version), 0) + 1 FROM policies WHERE code = %s", [code]).fetchone()[0]
    m.execute("UPDATE policies SET status = 'superseded' WHERE code = %s AND status = 'current'", [code])
    summary = f"{code} {title}"
    sha = L.put_embeddings(m, MODEL, [summary], fake_embed([summary]))[0]
    pid = m.execute("""INSERT INTO policies (code, version, status, folder, title, applies_found, in_scope, pages,
                                             file_name, added_by, summary_sha)
                       VALUES (%s, %s, 'current', 'GG', %s, true, true, 3, 'f.pdf', 'test', %s) RETURNING id""",
                    [code, version, title, sha]).fetchone()[0]
    for i, (section, text) in enumerate(clauses):
        ctx = f"{section} > {code}: {text}"
        m.execute("""INSERT INTO policy_clauses (policy_id, piece_id, ord, label, section, kind, text, context_text,
                                                 page_start, page_end, words, embed_sha)
                     VALUES (%s, %s, %s, %s, %s, 'clause', %s, %s, 1, 1, 1, text_sha(%s))""",
                  [pid, f"{code}:{i}", i, str(i), section, text, ctx, ctx])
    for i, (term, d) in enumerate(glossary):
        m.execute("""INSERT INTO policy_glossary (policy_id, ord, term, definition, page_start, page_end)
                     VALUES (%s, %s, %s, %s, 1, 1)""", [pid, i, term, d])
    return pid


def retire(m, code):
    m.execute("UPDATE policies SET status = 'retired' WHERE code = %s AND status = 'current'", [code])


def outbox(m, topic, **payload):
    m.execute("INSERT INTO outbox (topic, payload) VALUES (%s, %s::jsonb)", [topic, json.dumps(payload)])


HOSPICE = [("POLICY", "Hospice care is covered for a terminally ill member"),
           ("POLICY", "The member may revoke the hospice election at any time"),
           ("PROCEDURE", "Prior authorization is not required for hospice services"),
           ("PROCEDURE", "Room and board in a nursing facility is paid for hospice members")]
ECM = [("POLICY", "Enhanced care management lead care managers contact the member"),
       ("POLICY", "ECM providers receive referrals within ten business days"),
       ("PROCEDURE", "The care plan is shared with the member and the primary care provider")]
TERMS = [("Terminally Ill", "A medical prognosis of a life expectancy of twelve months or less"),
         ("Hospice Care", "Palliative care for a terminally ill member and the family")]


def library(m):
    a = add_policy(m, "GG.1503", HOSPICE, TERMS, title="Hospice services")
    b = add_policy(m, "GG.1355", ECM, [TERMS[0]], title="Enhanced Care Management")
    return a, b


def counts(s):
    return {t: s.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            for t in S.TABLES + ["indexed", "bm25_docs", "bm25_postings", "bm25_terms"]}


# ---------------------------------------------------------------- rebuild, sync, check
def test_rebuild_indexes_every_current_version_and_nothing_else(dbs):
    m, s = dbs
    a, b = library(m)
    old = add_policy(m, "GG.1600", [("POLICY", "An old rule")])
    new = add_policy(m, "GG.1600", [("POLICY", "A new rule"), ("POLICY", "Another new rule")])
    assert S.missing_texts(m)                       # clauses and glossary entries: no vectors yet
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    assert S.missing_texts(m) == []
    assert sorted(s.execute("SELECT policy_id, code, version FROM indexed").fetchall()) == sorted([
        (a, "GG.1503", 1), (b, "GG.1355", 1), (new, "GG.1600", 2)])
    assert old not in {r[0] for r in s.execute("SELECT policy_id FROM policy_clauses").fetchall()}
    c = counts(s)
    assert (c["policy_summaries"], c["policy_clauses"], c["policy_glossary"], c["glossary_wordings"]) == (
        3, 4 + 3 + 2, 3, 2)                         # "Terminally Ill" is in two glossaries, one wording
    assert c["bm25_docs"] == 3 + 9 + 2
    assert S.check(m, s) == []

    # each row's vector is main's vector for its text
    v_main = L.get_vectors(m, MODEL, [m.execute("SELECT embed_sha FROM policy_clauses WHERE policy_id = %s "
                                                "ORDER BY ord LIMIT 1", [a]).fetchone()[0]])[0]
    v_search = s.execute("SELECT vec::text FROM policy_clauses WHERE policy_id = %s ORDER BY ord LIMIT 1",
                         [a]).fetchone()[0]
    assert np.array_equal(np.array(v_search.strip("[]").split(","), dtype=np.float32), v_main)

    # a second rebuild gives the same index
    before = counts(s)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    assert counts(s) == before and S.check(m, s) == []


def test_sync_applies_the_outbox_and_applying_it_again_changes_nothing(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    # GG.1503 replaced (one clause reworded, one removed), GG.1355 retired, a new policy added
    v2 = add_policy(m, "GG.1503", HOSPICE[:2] + [("PROCEDURE", "Prior authorization is required for respite care")],
                    TERMS, title="Hospice services")
    outbox(m, "index_version", policy_id=v2, code="GG.1503")
    retire(m, "GG.1355")
    outbox(m, "unindex_version", code="GG.1355")
    new = add_policy(m, "GG.1700", [("POLICY", "Respite care is covered")])
    outbox(m, "index_version", policy_id=new, code="GG.1700")
    assert S.check(m, s)                            # out of step until the outbox is applied

    assert S.sync(m, s, embed=fake_embed, log=lambda *_: None) == 3
    assert S.check(m, s) == []
    assert m.execute("SELECT count(*) FROM outbox WHERE done_at IS NULL").fetchone()[0] == 0
    assert sorted(r[0] for r in s.execute("SELECT code FROM indexed").fetchall()) == [
        "GG.1503", "GG.1700"]
    assert s.execute("SELECT count(*) FROM policy_clauses WHERE code = 'GG.1355'").fetchone()[0] == 0

    # the same entries again (a crash before main marked them done): the same index
    before = counts(s)
    m.execute("UPDATE outbox SET done_at = NULL")
    assert S.sync(m, s, embed=fake_embed, log=lambda *_: None) == 3
    assert counts(s) == before and S.check(m, s) == []


def test_keyword_counts_follow_the_rows(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    texts = [r[0] for r in m.execute("SELECT context_text FROM policy_clauses c JOIN policies p ON p.id = c.policy_id "
                                     "WHERE p.status = 'current'").fetchall()]
    want = {}
    for t in texts:
        for w in set(tokens(t)):
            want[w] = want.get(w, 0) + 1
    assert dict(s.execute("SELECT term, df FROM bm25_terms WHERE scope = 'clause'").fetchall()) == want
    assert s.execute("SELECT n, total_len FROM bm25_corpus WHERE scope = 'clause'").fetchone() == (
        len(texts), sum(len(tokens(t)) for t in texts))

    # every version gone: nothing left counted
    s.execute("DELETE FROM indexed")
    assert set(counts(s).values()) == {0}
    assert s.execute("SELECT coalesce(sum(n), 0), coalesce(sum(total_len), 0) FROM bm25_corpus").fetchone() == (0, 0)


def test_rows_are_never_changed_in_place(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    for sql in ("UPDATE policy_clauses SET ord = ord", "UPDATE bm25_postings SET tf = tf",
                "UPDATE bm25_docs SET len = len"):
        with pytest.raises(psycopg.errors.RaiseException):
            s.execute(sql)


def test_a_row_without_a_vector_is_refused_and_the_index_is_unchanged(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    before = counts(s)
    pid = add_policy(m, "GG.1800", [("POLICY", "Something new")])
    m.execute("UPDATE policies SET summary_sha = NULL WHERE id = %s", [pid])
    S.embed_missing(m, fake_embed)
    with pytest.raises(S.IndexProblem, match="policy_summaries: 1 rows have no"):
        S.refresh(m, s, ["GG.1800"])
    assert counts(s) == before

    m.execute("UPDATE policies SET summary_sha = text_sha('GG.1800 title') WHERE id = %s", [pid])
    add_policy(m, "GG.1900", [("POLICY", "Not embedded")])
    with pytest.raises(S.IndexProblem, match="no embedding model"):
        S.rebuild(m, s, embed=None)
    assert counts(s) == before


def test_check_finds_what_differs(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    s.execute("DELETE FROM policy_clauses WHERE id = (SELECT min(id) FROM policy_clauses)")
    s.execute("DELETE FROM bm25_postings WHERE (scope, term, id) = "
              "(SELECT scope, term, id FROM bm25_postings WHERE scope = 'glossary' LIMIT 1)")
    retire(m, "GG.1355")
    problems = S.check(m, s)
    assert any("GG.1355 v1" in p and "not current in main" in p for p in problems)
    assert any(p.startswith("policy_clauses: 1 rows missing") for p in problems)
    assert any("length is not the sum" in p for p in problems)


def test_a_sync_that_fails_leaves_the_entry_pending_with_its_error(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    outbox(m, "index_version", policy_id=1)        # no code: nothing to index
    with pytest.raises(S.IndexProblem):
        S.sync(m, s, embed=fake_embed, log=lambda *_: None)
    attempts, error, done = m.execute("SELECT attempts, last_error, done_at FROM outbox").fetchone()
    assert attempts == 1 and "no policy code" in error and done is None


# ---------------------------------------------------------------- search in SQL
def test_bm25_in_sql_gives_bm25s_scores(dbs):
    import bm25s
    m, s = dbs
    library(m)
    add_policy(m, "GG.2000", [("POLICY", "Hospice hospice hospice room and board"), ("POLICY", "Board meetings")])
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    rows = s.execute("SELECT id FROM policy_clauses ORDER BY id").fetchall()
    ids = [r[0] for r in rows]
    texts = dict(m.execute("SELECT id, context_text FROM policy_clauses WHERE id = ANY(%s)", [ids]).fetchall())
    idx = bm25s.BM25()
    idx.index([tokens(texts[i]) for i in ids], show_progress=False)
    for q in ("hospice room and board for a terminally ill member", "referrals referrals within ten days", "zebra"):
        toks = tokens(q)
        known = [t for t in toks if t in idx.vocab_dict]
        want = idx.get_scores(known) if known else np.zeros(len(ids))
        got = dict((i, sc) for i, sc, _ in s.execute("SELECT * FROM bm25('clause', %s, NULL)", [toks]).fetchall())
        assert set(got) == {i for i, w in zip(ids, want) if w > 0}
        for i, w in zip(ids, want):
            if w > 0:
                assert got[i] == pytest.approx(float(w), rel=1e-5)


def test_rank_clauses_is_search_py_fusion(dbs):
    import bm25s
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    clauses = s.execute("SELECT id, policy_id FROM policy_clauses ORDER BY id").fetchall()
    ids = [c[0] for c in clauses]
    texts = dict(m.execute("SELECT id, context_text FROM policy_clauses WHERE id = ANY(%s)", [ids]).fetchall())
    pols = [r[0] for r in s.execute("SELECT policy_id FROM policy_summaries ORDER BY policy_id").fetchall()]
    summaries = dict(m.execute("SELECT p.id, e.text FROM policies p JOIN embeddings e ON e.text_sha = p.summary_sha "
                               "WHERE p.id = ANY(%s)", [pols]).fetchall())
    chunk_pol = np.array([pols.index(p) for _, p in clauses])

    def bm(texts_, toks):
        idx = bm25s.BM25()
        idx.index([tokens(t) for t in texts_], show_progress=False)
        known = [t for t in toks if t in idx.vocab_dict]
        return idx.get_scores(known) if known else np.zeros(len(texts_))

    for q in ("Is prior authorization required for hospice?", "ECM referrals within ten business days"):
        qv, toks = fake_embed([q])[0], tokens(q)
        dense = fake_embed([texts[i] for i in ids]) @ qv
        kw = bm([texts[i] for i in ids], toks)
        pol_rank = rrf(fake_embed([summaries[p] for p in pols]) @ qv) + rrf(bm([summaries[p] for p in pols], toks))
        score = rrf(dense) + KEYWORD_WEIGHT * rrf(kw) + POLICY_WEIGHT * rrf(pol_rank)[chunk_pol]
        want = sorted(((float(sc), i) for sc, i in zip(score, ids) if sc > 0), key=lambda x: (-x[0], x[1]))
        got = s.execute("SELECT id, score FROM rank_clauses(%s::vector, %s, 50, %s, %s, %s, %s)",
                        [pgvec(qv), toks, KEYWORD_WEIGHT, POLICY_WEIGHT, RRF_K, DEPTH]).fetchall()
        assert [i for i, _ in got] == [i for _, i in want]
        assert [sc for _, sc in got] == pytest.approx([sc for sc, _ in want], rel=1e-6)


def test_only_policies_keeps_their_clauses_ranked_then_in_document_order(dbs):
    m, s = dbs
    a, b, *_ = library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    q = "hospice room and board"
    got = s.execute("SELECT id, policy_id, score FROM rank_clauses(%s::vector, %s, 50, depth => 1, "
                    "policy_weight => 0, only_policies => %s)",
                    [pgvec(fake_embed([q])[0]), tokens(q), [b]]).fetchall()
    assert {p for _, p, _ in got} == {b} and len(got) == len(ECM)     # every clause of GG.1355
    zero = [i for i, _, sc in got if sc == 0]
    assert zero == sorted(zero)


def test_one_wording_in_several_policies_is_one_definition(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    q = "terminally ill life expectancy"
    got = s.execute("SELECT text_sha, ids, meaning FROM rank_glossary(%s::vector, %s, 5)",
                    [pgvec(fake_embed([q])[0]), tokens(q)]).fetchall()
    first_sha, first_ids, meaning = got[0]
    shared = [r[0] for r in s.execute("SELECT id FROM policy_glossary WHERE term = 'Terminally Ill' ORDER BY id")]
    assert first_ids == shared and len(shared) == 2       # GG.1503's and GG.1355's entries
    assert len({r[0] for r in got}) == len(got) == 2      # two wordings in the library
    assert 0 < meaning <= 1


def test_a_wording_is_counted_once_and_goes_with_its_last_entry(dbs):
    m, s = dbs
    library(m)
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    ill = L.text_sha(f"{TERMS[0][0]}: {TERMS[0][1]}")

    def wording():
        return s.execute("SELECT w.id, d.len FROM glossary_wordings w JOIN bm25_docs d ON d.scope = 'glossary' "
                         "AND d.id = w.id WHERE w.text_sha = %s", [ill]).fetchone()

    def glossary_counts():
        return (s.execute("SELECT n, total_len FROM bm25_corpus WHERE scope = 'glossary'").fetchone(),
                dict(s.execute("SELECT term, df FROM bm25_terms WHERE scope = 'glossary'").fetchall()))

    texts = [f"{t}: {d}" for t, d in TERMS]
    want_df = Counter(w for t in texts for w in set(tokens(t)))
    assert glossary_counts() == ((2, sum(len(tokens(t)) for t in texts)), dict(want_df))
    first = wording()

    # GG.1355 retired: GG.1503 still has the wording, so it and its counts stay as they were
    retire(m, "GG.1355")
    outbox(m, "unindex_version", code="GG.1355")
    S.sync(m, s, embed=fake_embed, log=lambda *_: None)
    assert wording() == first and glossary_counts()[0] == (2, sum(len(tokens(t)) for t in texts))
    assert S.check(m, s) == []

    # GG.1503 replaced by a version without the definition: the wording is gone, with its counts
    v2 = add_policy(m, "GG.1503", HOSPICE, TERMS[1:], title="Hospice services")
    outbox(m, "index_version", policy_id=v2, code="GG.1503")
    S.sync(m, s, embed=fake_embed, log=lambda *_: None)
    assert wording() is None
    assert glossary_counts() == ((1, len(tokens(texts[1]))), dict(Counter(set(tokens(texts[1])))))
    assert S.check(m, s) == []


def test_rank_glossary_is_search_py_definitions_ranking(dbs):
    """search.py ranks its definitions index (one row per wording): rrf(meaning) + 0.5 * rrf(bm25)."""
    import bm25s
    m, s = dbs
    library(m)
    add_policy(m, "GG.2100", [("POLICY", "Respite care")],
               [TERMS[1], ("Respite Care", "Short-term inpatient care to relieve the family caring for a member"),
                ("Member", "A person enrolled in the plan"), ("Family", "The member's relatives who give care")])
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    texts = sorted({f"{t}: {d}" for (t, d) in m.execute("SELECT term, definition FROM policy_glossary").fetchall()})
    emb = fake_embed(texts)
    idx = bm25s.BM25()
    idx.index([tokens(t) for t in texts], show_progress=False)
    for q in ("care for a terminally ill member and the family", "respite for the family", "zebra member"):
        qv, toks = fake_embed([q])[0], tokens(q)
        known = [t for t in toks if t in idx.vocab_dict]
        kw = idx.get_scores(known) if known else np.zeros(len(texts))
        score = rrf(emb @ qv) + KEYWORD_WEIGHT * rrf(kw)
        want = sorted(((float(sc), L.text_sha(t)) for sc, t in zip(score, texts) if sc > 0), key=lambda x: (-x[0], x[1]))
        got = s.execute("SELECT text_sha, score FROM rank_glossary(%s::vector, %s, 20)", [pgvec(qv), toks]).fetchall()
        assert [h for h, _ in got] == [h for _, h in want]
        assert [sc for _, sc in got] == pytest.approx([sc for sc, _ in want], rel=1e-6)
