"""Search over the policy library in the databases: the vector database ranks the clauses, and
search.py's Searcher does every step after the ranking, as it does over the files.

    main             the library (library_db.load): the current policies, their clauses, the merged
                     glossary. What a search returns and what Reed reads come from here.
    vector database  the search schema: each current policy's summary, clauses and glossary with
                     their vectors and keyword counts (search_db.py keeps it in step with main).
                     rank_clauses and rank_glossary do the ranking: meaning (pgvector), keywords
                     (BM25) and the policy match, fused by RRF, as search.py fuses them.

rank_clauses is asked for every clause it scores above zero (n => NULL), not a top 200: the steps
after it (an ECM search favouring ECM policies, a second look in one policy, neighbours, linked
clauses) reach past the top 200, and with every scored clause they see the same ranking the
files gave. The final order is made here from those scores, with the same arithmetic and the same
sort as search.py, so equal scores fall in the same order too.

The library is reloaded when the current policy versions change (library_db.stamp, checked before
each search): a policy added, replaced or retired in main is seen by the next search. Until the
vector database has indexed it (search_db.py sync), its clauses score 0 and a retired policy's
clauses, still there, are left out.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import embedder as E  # noqa: E402
import library_db  # noqa: E402
import search_db  # noqa: E402
from defined_terms import DefinedTerms  # noqa: E402
from search import (DEF_K, DEF_MIN_MEANING, DEPTH, KEYWORD_WEIGHT, POLICY_WEIGHT, RERANKER, RRF_K,  # noqa: E402
                    Searcher, plan_terms)
from split_policies import _norm  # noqa: E402
from textnorm import tokens  # noqa: E402


def pgvec(v) -> str:
    """A vector as pgvector's text form."""
    return "[" + ",".join(map(repr, np.asarray(v, dtype=np.float32).tolist())) + "]"


def _rrf(n: int, rows: np.ndarray, ranks: np.ndarray) -> np.ndarray:
    """search.rrf's values from ranks already worked out: 1/(k+rank) at rows, 0 elsewhere."""
    out = np.zeros(n)
    out[rows] = 1.0 / (RRF_K + ranks)
    return out


class PgSearcher(Searcher):
    def __init__(self, main, search, embedder=None, model=None):
        """main, search: connections (db.Shared, or psycopg connections with their search_path
        set) to the main database and the vector database. embedder: how questions become vectors
        (by default the search model in this process). model: an already loaded SentenceTransformer."""
        self.main, self.search_conn = main, search
        self.embedder = embedder or E.from_env(conn=main, st_model=model)
        search_db.check_model(search, self.embedder.model)
        dims = dict(search.execute("SELECT key, value FROM meta").fetchall()).get("dims")
        if dims is not None and int(dims) != self.embedder.dim:
            raise E.EmbedMismatch(f"the vector database holds {dims}-dimension vectors, "
                                  f"but questions would be embedded with {self.embedder.dim}")
        self.embedder.check()
        self.meta = {"model": self.embedder.model, "dims": self.embedder.dim}
        self.reranker, self._rr_cache, self.reranker_name = None, {}, RERANKER
        self.index_dir = self.data_dir = None
        self._defs = self._uses = None
        self._lock = threading.RLock()
        self._stamp = None
        self._load()

    # ---- the library -----------------------------------------------------------------
    def _load(self) -> None:
        stamp = library_db.stamp(self.main)
        lib = library_db.load(self.main)
        self.library = lib
        self.chunks = lib.chunks
        self.policies = {p["policy"]: p for p in lib.policies}
        self.pol_ids = [p["policy"] for p in lib.policies]
        self._shape()
        self._row_of = {cid: i for i, cid in enumerate(lib.clause_ids)}        # clause id -> row
        self._pid_of = dict(zip(self.pol_ids, lib.policy_ids))                  # code -> version id
        self._terms = DefinedTerms(definitions=lib.definitions, policies=lib.policies)
        self._defs = self._uses = None
        self._rr_cache = {}
        self._stamp = stamp

    def _fresh(self) -> None:
        """Reload the library if the current policy versions changed since it was loaded."""
        if library_db.stamp(self.main) != self._stamp:
            self._load()

    def current_library(self) -> library_db.Library:
        """The library as the next search reads it (the Policies tab browses this)."""
        with self._lock:
            self._fresh()
            return self.library

    def defined_terms(self) -> DefinedTerms:
        """The current library's defined terms (own definitions first, then AA.1000's)."""
        with self._lock:
            self._fresh()
            return self._terms

    # ---- searching ---------------------------------------------------------------------
    def search(self, query: str, k: int = 8, **kw) -> list[dict]:
        if kw.get("glossary"):
            raise ValueError("the glossary options are experiments: use search.Searcher over the files")
        if kw.get("mode", "hybrid") != "hybrid":
            raise ValueError("the vector database ranks in hybrid mode only: "
                             "measure the parts with search.Searcher over the files")
        with self._lock:
            self._fresh()
            return super().search(query, k, **kw)

    def _order(self, query, aliases, policies, mode, kw_weight, rr_opts, glossary=None):
        """Rank every clause for one query: rank_clauses scores them in the vector database, and
        the order is made as search.py makes it. Returns (order, score, meaning ranks, keyword
        ranks, rerank scores); a rank of 0 is none (outside the top DEPTH)."""
        q = self.embedder.query(query)
        toks = tokens(" ".join([query, *aliases]))
        w = KEYWORD_WEIGHT if kw_weight is None else kw_weight
        only = None
        if policies:
            inside = self.chunk_pol_ids_in(policies)       # refuses an unknown policy, as search.py does
            only = [self._pid_of[p] for p in policies]
        got = self.search_conn.execute(
            "SELECT id, meaning_rank, keyword_rank, policy_rank FROM rank_clauses("
            "%s::vector, %s, n => NULL, kw_weight => %s, policy_weight => %s, rrf_k => %s, depth => %s, "
            "only_policies => %s)", [pgvec(q), toks, w, POLICY_WEIGHT, RRF_K, DEPTH, only]).fetchall()
        n = len(self.chunks)
        rows = np.array([self._row_of.get(r[0], -1) for r in got], dtype=int)
        ranks = np.array([[x or 0 for x in r[1:]] for r in got], dtype=np.int64).reshape(-1, 3)
        keep = rows >= 0                                    # a clause main no longer holds: left out
        rows, ranks = rows[keep], ranks[keep]
        dense, kw, pol = (np.zeros(n, dtype=np.int64) for _ in range(3))
        for arr, col in ((dense, 0), (kw, 1), (pol, 2)):
            arr[rows] = ranks[:, col]
        part = lambda r: _rrf(n, np.flatnonzero(r), r[r > 0])  # noqa: E731
        score = part(dense) + w * part(kw) + POLICY_WEIGHT * part(pol)
        if policies:
            score = np.where(inside, score, 0)
        order = np.argsort(-score)
        rr = {}
        if rr_opts:
            order, rr = self._rerank(query, order, score, *rr_opts)
        return order, score, dense, kw, rr

    def _hit_ranks(self, dense, kw):
        """Each clause's meaning and keyword rank from the vector database (None: outside its
        top DEPTH, where search.py would give the full rank)."""
        return (lambda i: int(dense[i]) or None), (lambda i: int(kw[i]) or None)

    def definitions(self, query: str, k: int = DEF_K, min_meaning: float = DEF_MIN_MEANING,
                    aliases=(), rewrite=True) -> list[dict]:
        """search.py's definitions(), ranked by the vector database's rank_glossary. It ranks
        each wording; a merged glossary entry (wordings that differ only in spacing, case or a
        last full stop) takes its best wording's score and meaning."""
        with self._lock:
            self._fresh()
            if rewrite:
                query = plan_terms(query)
            q = self.embedder.query(query)
            toks = tokens(" ".join([query, *aliases]))
            got = self.search_conn.execute(
                "SELECT text_sha, score, meaning FROM rank_glossary(%s::vector, %s, n => NULL, "
                "kw_weight => %s, rrf_k => %s, depth => %s)",
                [pgvec(q), toks, KEYWORD_WEIGHT, RRF_K, DEPTH]).fetchall()
            row_of = self._def_rows()
            best: dict[int, tuple[float, float]] = {}
            for sha, score, meaning in got:
                j = row_of.get(sha)
                if j is not None:
                    s, m = best.get(j, (0.0, -1.0))
                    best[j] = (max(s, score), max(m, meaning))
            rows = self.library.definitions
            score = np.zeros(len(rows))
            for j, (s, _) in best.items():
                score[j] = s
            out = []
            for r, i in enumerate(np.argsort(-score)[:k], 1):
                if score[i] > 0 and best[i][1] >= min_meaning:
                    out.append({**rows[i], "meaning": round(best[i][1], 3), "rank": r})
            return out

    def _def_rows(self) -> dict[str, int]:
        """Each glossary wording's text_sha -> its merged row in library.definitions."""
        if self._defs is None:
            key = {(_norm(d["term"]), _norm(d["definition"])): j for j, d in enumerate(self.library.definitions)}
            out = {}
            for p in library_db.glossary_pieces(self.main):
                term, d = library_db.glossary_entry(p)
                j = key.get((_norm(term), _norm(d)))
                if j is not None:
                    out[library_db.text_sha(p["text"])] = j
            self._defs = out
        return self._defs

    def read_whole(self, hits: list[dict], max_words: int | None = None) -> list[dict]:
        with self._lock:
            if self._idx_of is None:
                self._idx_of = {c["id"]: n for n, c in enumerate(self.chunks)}
            hits = [h for h in hits if h["id"] in self._idx_of]     # found before a reload
            return super().read_whole(hits) if max_words is None else super().read_whole(hits, max_words)


# ---- command-line tools: the files, or the databases when --dsn is given --------------------
def add_args(ap, reed: bool = False) -> None:
    """--dsn, --search-dsn (and, for tools that ask Reed, --no-spend) on a tool's parser."""
    ap.add_argument("--dsn", help="the main database (Postgres): search the library there, not the files"
                    + ("; Reed's saved answers and spend are kept there too" if reed else ""))
    ap.add_argument("--search-dsn", help="the vector database, if not in the same database as main")
    if reed:
        ap.add_argument("--no-spend", action="store_true",
                        help="only saved answers: a request with none stops the run instead of calling the API")


def open_searcher(a, index_dir="data/index", data_dir="data/policies", **kw) -> Searcher:
    """The tool's searcher: PgSearcher over --dsn (and --search-dsn), else search.py's over the files."""
    if not getattr(a, "dsn", None):
        return Searcher(index_dir, data_dir, **kw)
    import db
    return PgSearcher(db.Shared("main", a.dsn), db.Shared("search", getattr(a, "search_dsn", None) or a.dsn), **kw)


def use_reed_store(a, searcher=None) -> None:
    """Where the tool's Reed keeps answers and spend: main (--dsn) or the files; --no-spend: saved only."""
    import db
    import llm
    store = None
    if getattr(a, "dsn", None):
        store = llm.PgStore(searcher.main if isinstance(searcher, PgSearcher) else db.Shared("main", a.dsn))
    llm.use_store(store, spend=not getattr(a, "no_spend", False))
