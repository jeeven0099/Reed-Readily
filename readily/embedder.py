"""Turning text into vectors: the one way the search model is reached.

Search needs a vector for every question or rule it looks up, and the library needs one for
every clause, summary and definition it holds. All of them come from the same model
(build_index.MODEL, bge-large-en-v1.5, 1,024 dimensions, unit length), and queries carry the
model's instruction prefix (build_index.QUERY_PREFIX) while passages do not.

The model runs inside the app's own process (LocalEmbedder), loaded once on first use; the
web server, its background work and a rebuild on a laptop all use it the same way
(docs/ARCHITECTURE.md §13 says why it is not a separate service, and when it would become one).

CachedEmbedder wraps it with the main database's embeddings table, keyed by the model and the
exact text embedded (a query with its prefix), so a question or rule asked again is never
embedded twice, even after a restart.

Every vector is checked: the model and the number of dimensions must be the ones the stored
vectors were built with, and each vector must be unit length. Nothing falls back to another
model.

    from embedder import from_env
    e = from_env(conn)                  # the model in this process, behind the database cache
    q = e.query("Does the P&P state ...")
"""
from __future__ import annotations

import threading
from collections import OrderedDict
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).parent))
from build_index import MODEL, QUERY_PREFIX  # noqa: E402

DIM = 1024                 # bge-large-en-v1.5
NORM_TOL = 1e-3
QUERY_MEMO = 2048          # queries remembered in this process (a second look searches the same text)
KINDS = ("query", "passage")


class EmbedMismatch(RuntimeError):
    """Vectors from a different model, or of the wrong shape: never mixed with the stored ones."""


def stored_text(kind: str, text: str) -> str:
    """Exactly what the model embeds for this text, which is also the cache key."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}, not {kind!r}")
    return QUERY_PREFIX + text if kind == "query" else text


def check_vectors(vecs: np.ndarray, n: int, model: str, dim: int = DIM, got_model: str | None = None) -> np.ndarray:
    """vecs as n x dim float32 unit vectors from `model`, or EmbedMismatch."""
    if got_model is not None and got_model != model:
        raise EmbedMismatch(f"the vectors are from {got_model}, but the stored vectors are {model}")
    vecs = np.asarray(vecs, dtype=np.float32)
    if vecs.ndim != 2 or vecs.shape != (n, dim):
        raise EmbedMismatch(f"expected {n} vectors of {dim} numbers, got shape {vecs.shape}")
    if n and (not np.isfinite(vecs).all() or np.abs(np.linalg.norm(vecs, axis=1) - 1).max() > NORM_TOL):
        raise EmbedMismatch("the vectors are not unit length")
    return vecs


class Embedder:
    """texts -> n x dim float32 unit vectors. Subclasses implement _embed(kind, texts)."""
    model: str = MODEL
    dim: int = DIM
    query_prefix: str = QUERY_PREFIX
    name = "embedder"

    def __init__(self):
        self._memo: OrderedDict[str, np.ndarray] = OrderedDict()
        self._memo_lock = threading.Lock()

    def _embed(self, kind: str, texts: list[str]) -> np.ndarray:
        raise NotImplementedError

    def check(self) -> None:
        """Ready to embed with the right model, or raise (loads the model)."""

    def passages(self, texts: list[str]) -> np.ndarray:
        """Clauses, summaries, definitions: embedded as they are."""
        return self._many("passage", list(texts))

    def queries(self, texts: list[str]) -> np.ndarray:
        """Questions and rules to search with: embedded with the query prefix."""
        texts = list(texts)
        out: list[np.ndarray | None] = [None] * len(texts)
        with self._memo_lock:
            for i, t in enumerate(texts):
                if t in self._memo:
                    self._memo.move_to_end(t)
                    out[i] = self._memo[t]
        todo = list(dict.fromkeys(t for t, v in zip(texts, out) if v is None))
        if todo:
            got = dict(zip(todo, self._many("query", todo)))
            with self._memo_lock:
                for t, v in got.items():
                    self._memo[t] = v
                while len(self._memo) > QUERY_MEMO:
                    self._memo.popitem(last=False)
            out = [v if v is not None else got[t] for t, v in zip(texts, out)]
        return np.vstack(out).astype(np.float32) if out else np.zeros((0, self.dim), np.float32)

    def query(self, text: str) -> np.ndarray:
        return self.queries([text])[0]

    __call__ = passages     # an Embed (texts -> vectors) for policy_ingest and search_db

    def _many(self, kind: str, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), np.float32)
        for t in texts:
            if not isinstance(t, str) or not t.strip():
                raise ValueError("every text to embed must be a non-empty string")
        return check_vectors(self._embed(kind, texts), len(texts), self.model, self.dim)


class LocalEmbedder(Embedder):
    """The model in this process, loaded on first use (or given, already loaded)."""
    name = "local"

    def __init__(self, st_model=None, model: str = MODEL):
        super().__init__()
        self.model, self._st, self._lock = model, st_model, threading.Lock()

    @property
    def st(self):
        """The loaded SentenceTransformer (loads it the first time)."""
        if self._st is None:
            with self._lock:
                if self._st is None:
                    from build_index import load_model
                    self._st = load_model(self.model)
        return self._st

    @property
    def loaded(self):
        return self._st

    def check(self) -> None:
        got = self.st.get_embedding_dimension()
        if got != self.dim:
            raise EmbedMismatch(f"{self.model} gives {got} dimensions, not {self.dim}")

    def _embed(self, kind, texts):
        return self.st.encode([stored_text(kind, t) for t in texts], batch_size=16,
                              normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)


class CachedEmbedder(Embedder):
    """Another embedder, in front of the main database's embeddings table (search_path set to
    the main schema). Texts already stored for this model are read back; the rest are embedded
    and stored. Serialised on one connection, so it is safe to share between threads."""
    name = "cached"

    def __init__(self, inner: Embedder, conn):
        super().__init__()
        self.inner, self.conn, self.model, self.dim = inner, conn, inner.model, inner.dim
        self._lock = threading.Lock()
        self.hits = self.misses = 0

    def check(self) -> None:
        self.inner.check()

    def _embed(self, kind, texts):
        from library_db import text_sha
        keys = [stored_text(kind, t) for t in texts]
        shas = [text_sha(k) for k in keys]
        with self._lock:
            have = dict(self.conn.execute(
                "SELECT text_sha, vec FROM embeddings WHERE model = %s AND text_sha = ANY(%s)",
                [self.model, list(set(shas))]).fetchall())
        todo = list(dict.fromkeys(t for t, h in zip(texts, shas) if h not in have))
        self.hits += sum(h in have for h in shas)
        self.misses += len(todo)
        if todo:
            new = self.inner._many(kind, todo)
            rows = [(self.model, stored_text(kind, t), v.tolist()) for t, v in zip(todo, new)]
            with self._lock:
                with self.conn.cursor() as cur:
                    cur.executemany("INSERT INTO embeddings (model, text, vec) VALUES (%s, %s, %s) "
                                    "ON CONFLICT (model, text_sha) DO NOTHING", rows)
            have.update({text_sha(stored_text(kind, t)): v for t, v in zip(todo, new)})
        return np.array([have[h] for h in shas], dtype=np.float32).reshape(len(texts), -1)


def from_env(conn=None, st_model=None) -> Embedder:
    """The embedder this process should use: the model in this process (st_model, if one is
    already loaded). With conn (main schema), stored vectors are reused and new ones kept."""
    e: Embedder = LocalEmbedder(st_model)
    return CachedEmbedder(e, conn) if conn is not None else e


def local_model(e: Embedder):
    """The SentenceTransformer behind e if one is loaded in this process, else None."""
    while isinstance(e, CachedEmbedder):
        e = e.inner
    return e.loaded if isinstance(e, LocalEmbedder) else None
