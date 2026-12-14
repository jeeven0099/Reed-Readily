"""How text becomes vectors (readily/embedder.py): queries carry the model's prefix and passages
do not; vectors are checked (model, shape, unit length) before anything uses them; and the
database cache embeds each text once.

A fake model stands in for the real one, so nothing is loaded. The cache tests need a
disposable Postgres (READILY_TEST_DSN) and are skipped without one.
"""
import hashlib
import os
import sys
import uuid
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import embedder as E  # noqa: E402

DIM = E.DIM


def vec(text: str, dim: int = DIM) -> np.ndarray:
    v = np.random.default_rng(int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)).standard_normal(dim)
    return (v / np.linalg.norm(v)).astype(np.float32)


class Fake(E.Embedder):
    """Vectors from a hash of exactly the text the model would see; remembers every call."""
    name = "fake"

    def __init__(self):
        super().__init__()
        self.calls: list[tuple[str, list[str]]] = []

    def _embed(self, kind, texts):
        self.calls.append((kind, list(texts)))
        return np.vstack([vec(E.stored_text(kind, t)) for t in texts])


# ---------------------------------------------------------------- prefix, memo, checks
def test_queries_get_the_prefix_and_passages_do_not():
    f = Fake()
    q, p = f.query("hospice election"), f.passages(["hospice election"])[0]
    assert np.allclose(q, vec(E.QUERY_PREFIX + "hospice election"))
    assert np.allclose(p, vec("hospice election"))
    assert not np.allclose(q, p)


def test_a_query_asked_again_is_not_embedded_again():
    f = Fake()
    a = f.queries(["one", "two", "one"])
    b = f.query("two")
    assert f.calls == [("query", ["one", "two"])]
    assert np.allclose(a[1], b) and np.allclose(a[0], a[2])


def test_the_embedder_is_an_embed_callable_for_passages():
    f = Fake()
    assert np.allclose(f(["a clause"]), f.passages(["a clause"]))
    assert f.calls[0][0] == "passage"


def test_empty_input_gives_no_vectors_and_blank_text_is_refused():
    f = Fake()
    assert f.passages([]).shape == (0, DIM) and f.queries([]).shape == (0, DIM)
    with pytest.raises(ValueError):
        f.passages(["fine", "  "])


@pytest.mark.parametrize("bad, why", [
    (np.ones((2, DIM), np.float32), "unit length"),
    (np.vstack([vec("a")] * 3), "shape"),
    (np.vstack([vec("a", 768)] * 2), "shape"),
])
def test_wrong_vectors_are_refused(bad, why):
    with pytest.raises(E.EmbedMismatch, match=why):
        E.check_vectors(bad, 2, E.MODEL)


def test_another_model_is_refused():
    with pytest.raises(E.EmbedMismatch, match="BAAI/bge-base-en-v1.5"):
        E.check_vectors(np.vstack([vec("a")]), 1, E.MODEL, got_model="BAAI/bge-base-en-v1.5")


def test_from_env_is_the_model_in_this_process_loaded_only_when_needed():
    e = E.from_env()
    assert isinstance(e, E.LocalEmbedder)
    assert E.local_model(e) is None                       # nothing loaded until something is embedded


# ---------------------------------------------------------------- the database cache
DSN = os.environ.get("READILY_TEST_DSN")
needs_db = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")


@pytest.fixture
def conn():
    import db
    import psycopg
    name = f"t_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(DSN, autocommit=True) as c:
        db.migrate(c, db.STORES["main"].folder, name)
        c.execute(f"SET search_path TO {name}, public")
        yield c
        c.execute(f"DROP SCHEMA IF EXISTS {name} CASCADE")


@needs_db
def test_the_cache_embeds_each_text_once_and_keeps_exactly_what_was_embedded(conn):
    f = Fake()
    c = E.CachedEmbedder(f, conn)
    first = c.queries(["Does the P&P state X?", "Does the P&P state Y?"])
    assert f.calls == [("query", ["Does the P&P state X?", "Does the P&P state Y?"])]
    stored = dict(conn.execute("SELECT text, vec FROM embeddings WHERE model = %s", [E.MODEL]).fetchall())
    assert set(stored) == {E.QUERY_PREFIX + "Does the P&P state X?", E.QUERY_PREFIX + "Does the P&P state Y?"}

    f2 = Fake()
    again = E.CachedEmbedder(f2, conn).queries(["Does the P&P state Y?", "Does the P&P state X?"])
    assert f2.calls == []                                  # a new process: read back, not embedded
    assert np.allclose(again, first[::-1])


@needs_db
def test_a_query_and_a_passage_with_the_same_words_are_kept_apart(conn):
    f = Fake()
    c = E.CachedEmbedder(f, conn)
    q, p = c.query("hospice"), c.passages(["hospice"])[0]
    assert not np.allclose(q, p)
    assert conn.execute("SELECT count(*) FROM embeddings").fetchone()[0] == 2


@needs_db
def test_the_cache_reuses_vectors_the_library_already_stored(conn):
    import library_db as L
    L.put_embeddings(conn, E.MODEL, ["a stored clause"], np.vstack([vec("a stored clause")]))
    f = Fake()
    out = E.CachedEmbedder(f, conn).passages(["a stored clause", "a new clause"])
    assert f.calls == [("passage", ["a new clause"])]
    assert np.allclose(out[0], vec("a stored clause"))


@needs_db
def test_the_cache_answers_a_new_process_without_embedding_again(conn):
    E.CachedEmbedder(Fake(), conn).passages(["a clause", "another clause"])
    f = Fake()
    c = E.CachedEmbedder(f, conn)
    out = c.passages(["another clause", "a clause"])
    assert f.calls == [] and (c.hits, c.misses) == (2, 0)
    assert np.allclose(out[0], vec("another clause"))
