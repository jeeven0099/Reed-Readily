"""search_pg.PgSearcher: ranked by the vector database, the same clauses, in the same order, as
search.py's Searcher over the same library; a policy added in main is seen by the next search and
ranks once the vector database has indexed it; a retired one is gone at once; definitions come from
the merged glossary. Also llm.PgStore: Reed's saved answers and spend in the main database.

Needs READILY_TEST_DSN (a disposable Postgres with pgvector), like test_search_db.py, whose scratch
schemas and stand-in embedder it uses. Skipped when the variable is unset.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import embedder as E  # noqa: E402
import library_db as L  # noqa: E402
import llm  # noqa: E402
import search_db as S  # noqa: E402
from search import Searcher  # noqa: E402
from search_pg import PgSearcher  # noqa: E402
import test_search_db  # noqa: E402
from test_search_db import DSN, TERMS, add_policy, fake_embed, library, outbox, retire  # noqa: E402
from textnorm import tokens  # noqa: E402

pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
dbs = test_search_db.dbs      # the scratch main (and search) schemas


class FakeEmbedder(E.Embedder):
    name = "fake"

    def _embed(self, kind, texts):
        return fake_embed(texts)


def file_searcher(m) -> Searcher:
    """search.py's Searcher over the library in main, its index built in memory (what build_index
    makes from the same rows), with the same stand-in vectors."""
    import bm25s
    lib = L.load(m)
    s = Searcher.__new__(Searcher)
    s.chunks, s.policies = lib.chunks, {p["policy"]: p for p in lib.policies}
    s.pol_ids = [p["policy"] for p in lib.policies]
    summaries = dict(m.execute("SELECT p.code, e.text FROM policies p JOIN embeddings e ON e.text_sha = p.summary_sha "
                               "WHERE p.status = 'current'").fetchall())
    pol_texts = [summaries[p] for p in s.pol_ids]
    s.chunk_emb = fake_embed([c["context_text"] for c in s.chunks])
    s.pol_emb = fake_embed(pol_texts)

    def bm(texts):
        idx = bm25s.BM25()
        idx.index([tokens(t) for t in texts], show_progress=False)
        return idx
    s.chunk_bm25, s.pol_bm25 = bm([c["context_text"] for c in s.chunks]), bm(pol_texts)
    s._shape()
    s.embedder = FakeEmbedder()
    s.reranker, s._rr_cache, s._defs, s._uses = None, {}, None, None
    return s


def pg_searcher(m, s) -> PgSearcher:
    """A PgSearcher over main and the vector database, indexed from main first."""
    S.rebuild(m, s, embed=fake_embed, log=lambda *_: None)
    return PgSearcher(m, s, embedder=FakeEmbedder())


def found(hits):
    return [(h["id"], h["via"], h["how"]) for h in hits]


# every title and query names the member, so every policy and clause ranks (no score-0 ties, whose
# order search.py leaves to numpy's sort); each clause gets a different number of filler words, so no
# two are the same length and no two keyword scores tie
PARITY = {
    "GG.1355": ("Enhanced Care Management member", [
        ("POLICY", "Lead care managers contact the member"),
        ("POLICY", "ECM providers receive referrals within ten business days of the member request"),
        ("PROCEDURE", "The care plan is shared with the member, the primary care provider, and the family "
                      "caregivers who agree to it")]),
    "GG.1503": ("Hospice services for a member", [
        ("POLICY", "Hospice care is covered"),
        ("POLICY", "A terminally ill member may revoke the hospice election"),
        ("PROCEDURE", "Prior authorization is not required for hospice services given by a network provider "
                      "to a member"),
        ("PROCEDURE", "Room and board in a nursing facility is paid for hospice members who live there "
                      "during the election period, at the rate the state publishes")]),
    "GG.1700": ("Respite for a member", [
        ("POLICY", "Respite care is covered for the family of a member who needs a short break from daily caregiving"),
        ("PROCEDURE", "Respite needs prior authorization")]),
}
QUERIES = ["Is prior authorization required for hospice for a member?",
           "ECM referrals for a member within ten business days",
           "room and board for a terminally ill member",
           "member care plan shared with the primary care provider"]


def test_the_same_clauses_as_the_file_searcher(dbs):
    m, s = dbs
    n = 0
    for code, (title, clauses) in PARITY.items():
        padded = []
        for section, text in clauses:
            n += 1
            padded.append((section, text + " detail" * n))
        add_policy(m, code, padded, TERMS if code == "GG.1503" else (), title=title)
    f, p = file_searcher(m), pg_searcher(m, s)
    for q in QUERIES:
        kw = f._bm25(f.chunk_bm25, tokens(q))
        assert len(set(kw[kw > 0])) == (kw > 0).sum(), "the test library must not tie"
        for opts in ({}, {"k": 2}, {"k": 3, "neighbours": False}, {"program": "ECM"}, {"follow": True, "link": True},
                     {"k": 2, "policies": ["GG.1503"], "neighbours": False}):
            want, got = f.search(q, **opts), p.search(q, **opts)
            assert found(got) == found(want), (q, opts)
            assert [h["text"] for h in got] == [h["text"] for h in want]
            assert [h["score"] for h in got] == pytest.approx([h["score"] for h in want], rel=1e-4)
        assert p.read_whole(p.search(q)) == f.read_whole(f.search(q))


def test_a_policy_added_or_retired_is_seen_by_the_next_search(dbs):
    m, s = dbs
    library(m)
    p = pg_searcher(m, s)
    q = "respite care for the family"
    assert {h["policy"] for h in p.search(q)} == {"GG.1503", "GG.1355"}

    pid = add_policy(m, "GG.1700", [("POLICY", "Respite care is covered for the family of a member")], title="Respite")
    outbox(m, "index_version", policy_id=pid, code="GG.1700")    # as policy_ingest queues it
    new = [h for h in p.search(q, k=20) if h["policy"] == "GG.1700"]
    assert "GG.1700" in p.policies                                  # in the library at once
    assert all(h["score"] == 0 for h in new)                        # not ranked until indexed
    S.sync(m, s, embed=fake_embed, log=lambda *_: None)
    assert p.search(q, k=1)[0]["policy"] == "GG.1700"

    retire(m, "GG.1355")
    assert "GG.1355" not in {h["policy"] for h in p.search(q)}
    assert "GG.1355" not in p.policies


def test_definitions_are_the_merged_glossary_rows(dbs):
    m, s = dbs
    library(m)
    p = pg_searcher(m, s)
    got = p.definitions("life expectancy of a terminally ill member", k=2)
    assert [d["term"] for d in got][0] == "Terminally Ill"
    ill = got[0]
    assert {u["policy"] for u in ill["used_by"]} == {"GG.1503", "GG.1355"}   # one row for both policies
    assert len({d["id"] for d in got}) == len(got) and [d["rank"] for d in got] == list(range(1, len(got) + 1))
    assert p.definitions("terminally ill", k=2, min_meaning=1.01) == []
    assert p.defined_terms().find("GG.1355", "A Terminally Ill member")[0]["policy"] == "GG.1355"


def test_experiment_options_are_refused(dbs):
    m, s = dbs
    library(m)
    p = pg_searcher(m, s)
    with pytest.raises(ValueError, match="glossary"):
        p.search("hospice", glossary="layer")
    with pytest.raises(ValueError, match="hybrid"):
        p.search("hospice", mode="meaning")


# ---------------------------------------------------------------- Reed's saved answers
def test_pg_store_keeps_the_answer_and_its_cost_together(dbs):
    m, _ = dbs
    store = llm.PgStore(m)
    assert store.get("verdict", "k1") is None
    out = {"model": "opus-5-5", "parsed": {"verdict": "covered"}}
    store.put("verdict", "k1", out, {"model": "opus-5-5", "effort": "low", "input_tokens": 10, "output_tokens": 5,
                                     "cost_usd": 0.01})
    assert store.get("verdict", "k1") == out
    assert m.execute("SELECT step, cache_key, input_tokens, cost_usd::float8 FROM llm_calls").fetchall() == [
        ("verdict", "k1", 10, 0.01)]


def test_spend_off_never_calls_the_api(dbs):
    m, _ = dbs
    store = llm.PgStore(m)
    reed = llm.Reed("opus-5-5", "low", store=store, spend=False)
    args = ("verdict", "system", "user", {"type": "object"})
    with pytest.raises(llm.NotSaved):
        reed.call(*args)
    key = llm.request_key({"model": llm.api_model("opus-5-5"), "effort": "low", "system": "system",
                           "user": "user", "schema": {"type": "object"}})
    store.put("verdict", key, {"model": "opus-5-5", "parsed": {"a": 1}},
              {"model": "opus-5-5", "effort": "low", "cost_usd": 0})
    assert reed.call(*args)["parsed"] == {"a": 1}
    assert m.execute("SELECT count(*) FROM llm_calls").fetchone()[0] == 1
