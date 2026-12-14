"""The vector database (db/search, schema "search"): filled from the main database, never edited by hand.

    rebuild    empty it and index every current policy version in main: its summary, clauses and
               glossary
    sync       apply main's outbox in order (what policy_ingest wrote when a policy was added,
               replaced or retired), then mark each entry done
    check      compare it with main: the versions indexed, each row's text key and vector, the
               keyword counts. Changes nothing
    embed      give every current clause and glossary entry in main a vector (glossary entries
               imported before policy_ingest embedded them have none until this runs); also done by
               rebuild and sync

Indexing a version reads its rows and their vectors from main (main's embeddings table) and writes,
in one transaction of the vector database: its row in indexed, its vector rows, and their keyword
counts (tokens made here by textnorm.tokens, as search.py makes them). Definitions are counted once
per wording: a wording already indexed for another policy is not counted again. Indexing first removes
whatever was indexed for that code, so it is the same whether it runs once or twice: an outbox entry
applied again, or after a crash between the two databases' commits, changes nothing.

Vectors come from embedder.py: the search model (build_index.MODEL) on this machine's CPU;
nothing is billed.

    python readily/search_db.py rebuild --main-dsn "..." --search-dsn "..."
    python readily/search_db.py sync          # $DATABASE_URL; $SEARCH_DATABASE_URL, else the same database
    python readily/search_db.py check

Connections given to the functions here have their search_path set: main's schema for `main`,
the search schema and pgvector's schema for `search` (see open_search).
"""
from __future__ import annotations

import json, sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import library_db as L  # noqa: E402
from build_index import MODEL  # noqa: E402
from textnorm import tokens  # noqa: E402

Embed = Callable[[list[str]], np.ndarray]
VEC = "'[' || array_to_string(e.vec, ',') || ']'"   # main's real[] as pgvector's text form


class IndexProblem(RuntimeError):
    pass


# ---------------------------------------------------------------- what is indexed
@dataclass(frozen=True)
class Part:
    table: str          # the search table
    scope: str          # its keyword scope
    columns: tuple      # the search table's columns, before text_sha and vec
    select: str         # main: the values of those columns
    sha: str            # main: the text's key in embeddings
    text: str           # main: the text searched (embedded and counted for keywords)
    source: str         # main: FROM ... WHERE, for the versions %(ids)s; embeddings joined as e
    by_wording: bool = False    # keyword counts per distinct text (glossary_wordings), not per row

    def read_sql(self) -> str:
        return f"SELECT {self.select}, {self.sha}, {VEC}, {self.text} {self.source}"

    def check_sql(self) -> str:
        return f"SELECT {self.select.split(',')[0]}, {self.sha}, md5({VEC}) {self.source}"


def _emb(sha: str) -> str:
    return f"LEFT JOIN embeddings e ON e.model = %(model)s AND e.text_sha = {sha}"


PARTS = (
    Part("policy_summaries", "summary",
         ("policy_id", "code", "title", "folder", "lines_of_business", "in_scope"),
         "p.id, p.code, p.title, p.folder, p.lines_of_business, p.in_scope", "p.summary_sha", "e.text",
         f"FROM policies p {_emb('p.summary_sha')} WHERE p.id = ANY(%(ids)s) ORDER BY p.id"),
    Part("policy_clauses", "clause",
         ("id", "policy_id", "code", "piece_id", "ord", "section"),
         "c.id, c.policy_id, p.code, c.piece_id, c.ord, c.section", "c.embed_sha", "c.context_text",
         f"FROM policy_clauses c JOIN policies p ON p.id = c.policy_id {_emb('c.embed_sha')} "
         "WHERE c.policy_id = ANY(%(ids)s) ORDER BY c.id"),
    Part("policy_glossary", "glossary",
         ("id", "policy_id", "code", "ord", "term"),
         "g.id, g.policy_id, p.code, g.ord, g.term", "g.embed_sha", "g.term || ': ' || g.definition",
         f"FROM policy_glossary g JOIN policies p ON p.id = g.policy_id {_emb('g.embed_sha')} "
         "WHERE g.policy_id = ANY(%(ids)s) ORDER BY g.id", by_wording=True),
)
TABLES = [p.table for p in PARTS] + ["glossary_wordings"]

# the texts each current row is searched by, and their keys in embeddings (for embed_missing)
SEARCH_TEXTS = """
    SELECT c.context_text, c.embed_sha FROM policy_clauses c
      JOIN policies p ON p.id = c.policy_id WHERE p.status = 'current'
    UNION ALL
    SELECT g.term || ': ' || g.definition, g.embed_sha FROM policy_glossary g
      JOIN policies p ON p.id = g.policy_id WHERE p.status = 'current'"""


def open_search(conn, schema: str = "search") -> None:
    """Point a connection at the search schema, with pgvector's schema after it."""
    ext = conn.execute("SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace "
                       "WHERE e.extname = 'vector'").fetchone()
    if not ext:
        raise IndexProblem("the vector extension is not installed: run  python readily/db.py migrate search")
    conn.execute(f"SET search_path TO {schema}, {ext[0]}, public")


def check_model(search, model: str = MODEL) -> None:
    got = dict(search.execute("SELECT key, value FROM meta").fetchall())
    if got.get("model") != model:
        raise IndexProblem(f"the vector database holds {got.get('model')} vectors, not {model}")


def current_versions(main, codes: list[str] | None = None) -> list[tuple[int, str, int]]:
    """(id, code, version) of the current policy versions (only these codes, if given)."""
    sql = "SELECT id, code, version FROM policies WHERE status = 'current'"
    if codes is not None:
        return main.execute(sql + " AND code = ANY(%s) ORDER BY id", [codes]).fetchall()
    return main.execute(sql + " ORDER BY id").fetchall()


# ---------------------------------------------------------------- vectors in main
def missing_texts(main, model: str = MODEL) -> list[str]:
    """The texts of current rows that main has no vector for, each once."""
    rows = main.execute(f"""SELECT DISTINCT ON (h) t FROM ({SEARCH_TEXTS}) x (t, h)
                            WHERE NOT EXISTS (SELECT 1 FROM embeddings e WHERE e.model = %s AND e.text_sha = x.h)
                            ORDER BY h""", [model]).fetchall()
    return [t for (t,) in rows]


def embed_missing(main, embed: Embed | None, model: str = MODEL, log=print) -> int:
    """Embed the texts of current rows that have no vector and store them in main. Returns how many."""
    todo = missing_texts(main, model)
    if not todo:
        return 0
    if embed is None:
        raise IndexProblem(f"{len(todo)} texts have no vector yet and no embedding model was given")
    log(f"embedding {len(todo)} texts with {model}")
    vecs = np.asarray(embed(todo), dtype=np.float32)
    if vecs.shape[0] != len(todo):
        raise IndexProblem("the embedder returned the wrong number of vectors")
    with main.transaction():
        L.put_embeddings(main, model, todo, vecs)
    return len(todo)


# ---------------------------------------------------------------- writing the index
def _read(main, ids: list[int], model: str) -> dict[str, list[tuple]]:
    """Each part's rows for these versions, from main; refuses if a row has no vector.
    A row: the part's columns, then text_sha, vector, text."""
    out = {}
    for part in PARTS:
        rows = main.execute(part.read_sql(), {"model": model, "ids": ids}).fetchall()
        bad = [r[0] for r in rows if r[-2] is None]
        if bad:
            raise IndexProblem(f"{part.table}: {len(bad)} rows have no {model} vector "
                               f"(first: {bad[:5]}); run  python readily/search_db.py embed")
        out[part.table] = rows
    return out


def _count_keywords(cur, scope: str, units: list[tuple[int, str]]) -> None:
    """Keyword counts of (id, text) units."""
    toks = [(uid, tokens(text)) for uid, text in units]
    with cur.copy("COPY bm25_docs (scope, id, len) FROM STDIN") as cp:
        for uid, t in toks:
            cp.write_row((scope, uid, len(t)))
    with cur.copy("COPY bm25_postings (scope, term, id, tf) FROM STDIN") as cp:
        for uid, t in toks:
            for term, tf in Counter(t).items():
                cp.write_row((scope, term, uid, tf))


def _write(search, versions: list[tuple[int, str, int]], rows: dict[str, list[tuple]]) -> dict:
    """Insert versions and their rows (already read from main) into the vector database."""
    with search.cursor() as cur:
        with cur.copy("COPY indexed (policy_id, code, version) FROM STDIN") as cp:
            for vid, code, version in versions:
                cp.write_row((vid, code, version))
        counts = {}
        for part in PARTS:
            data = rows[part.table]
            if part.by_wording:     # the wordings not indexed yet: before the rows, which refer to them
                text_of = {r[-3]: r[-1] for r in data}
                units = cur.execute("INSERT INTO glossary_wordings (text_sha) SELECT unnest(%s::text[]) "
                                    "ON CONFLICT (text_sha) DO NOTHING RETURNING id, text_sha",
                                    [sorted(text_of)]).fetchall()
                units = [(wid, text_of[h]) for wid, h in units]
            else:
                units = [(r[0], r[-1]) for r in data]
            cols = ", ".join(part.columns + ("text_sha", "vec"))
            with cur.copy(f"COPY {part.table} ({cols}) FROM STDIN") as cp:
                for r in data:
                    cp.write_row(r[:-1])
            _count_keywords(cur, part.scope, units)
            counts[part.table] = len(data)
    return counts


def _lock(search) -> None:
    search.execute("SELECT pg_advisory_xact_lock(hashtext('readily.search.index'))")


def refresh(main, search, codes: list[str], model: str = MODEL) -> dict:
    """Make the vector database agree with main for these policy codes: their current version indexed
    (replacing whatever was), or nothing when none is current. Returns the rows written per table."""
    versions = current_versions(main, codes)
    rows = _read(main, [v[0] for v in versions], model)
    with search.transaction():
        _lock(search)
        search.execute("DELETE FROM indexed WHERE code = ANY(%s) OR policy_id = ANY(%s)",
                       [codes, [v[0] for v in versions]])
        return _write(search, versions, rows)


def rebuild(main, search, model: str = MODEL, embed: Embed | None = None, log=print) -> dict:
    """Empty the vector database and index every current version in main, in one transaction."""
    check_model(search, model)
    embed_missing(main, embed, model, log)
    versions = current_versions(main)
    rows = _read(main, [v[0] for v in versions], model)
    with search.transaction():
        _lock(search)
        search.execute(f"TRUNCATE indexed, {', '.join(TABLES)}, bm25_docs, bm25_postings, bm25_terms, bm25_corpus")
        counts = _write(search, versions, rows)
        log(f"{len(versions)} policy versions indexed")
    for t in TABLES + ["bm25_postings", "bm25_terms"]:
        search.execute(f"ANALYZE {t}")
    return counts


def _payload_code(topic: str, payload: dict) -> str | None:
    """The policy code an outbox entry is about; None for a rebuild."""
    if topic == "rebuild":
        return None
    if payload.get("kind", "policy") != "policy" or not payload.get("code"):
        raise IndexProblem(f"outbox entry {topic} {payload}: no policy code to index")
    return payload["code"]


def sync(main, search, model: str = MODEL, embed: Embed | None = None, log=print) -> int:
    """Apply main's pending outbox entries in order. An entry that fails is left pending, with its
    error, and stops the run (later entries may depend on it). Returns how many were applied."""
    check_model(search, model)
    if not main.execute("SELECT pg_try_advisory_lock(hashtext('readily.search.sync'))").fetchone()[0]:
        raise IndexProblem("another sync is running")
    try:
        pending = main.execute("SELECT id, topic, payload FROM outbox WHERE done_at IS NULL ORDER BY id").fetchall()
        if pending:
            embed_missing(main, embed, model, log)
        done = 0
        for oid, topic, payload in pending:
            try:
                code = _payload_code(topic, payload)
                if code is None:
                    rebuild(main, search, model, embed, log)
                else:
                    counts = refresh(main, search, [code], model)
                    log(f"outbox {oid} {topic} {code}: {counts}")
            except Exception as e:
                main.execute("UPDATE outbox SET attempts = attempts + 1, last_error = %s WHERE id = %s",
                             [f"{type(e).__name__}: {e}"[:2000], oid])
                raise
            main.execute("UPDATE outbox SET attempts = attempts + 1, last_error = NULL, done_at = now() "
                         "WHERE id = %s", [oid])
            done += 1
        return done
    finally:
        main.execute("SELECT pg_advisory_unlock(hashtext('readily.search.sync'))")


# ---------------------------------------------------------------- comparing the two
def check(main, search, model: str = MODEL) -> list[str]:
    """What differs between main and the vector database (empty: they agree)."""
    problems = []
    got = dict(search.execute("SELECT key, value FROM meta").fetchall())
    if got.get("model") != model:
        return [f"the vector database holds {got.get('model')} vectors, not {model}"]
    want = {tuple(v) for v in current_versions(main)}
    have = {tuple(v) for v in search.execute("SELECT policy_id, code, version FROM indexed").fetchall()}
    for v in sorted(want - have):
        problems.append(f"{v[1]} v{v[2]} (id {v[0]}) is current in main but not indexed")
    for v in sorted(have - want):
        problems.append(f"{v[1]} v{v[2]} (id {v[0]}) is indexed but not current in main")
    ids = [v[0] for v in want]
    for part in PARTS:
        problems += _compare_part(main, search, part, ids, model)
    problems += _check_bm25(search)
    return problems


def _compare_part(main, search, part: Part, ids: list[int], model: str) -> list[str]:
    """Rows, text keys and vectors of one table, main against search."""
    main_rows = main.execute(part.check_sql(), {"model": model, "ids": ids}).fetchall()
    search_rows = search.execute(f"SELECT {part.columns[0]}, text_sha, md5(vec::text) FROM {part.table}").fetchall()
    m = {r[0]: r[1:] for r in main_rows}
    s = {r[0]: r[1:] for r in search_rows}
    out = []
    if set(m) != set(s):
        out.append(f"{part.table}: {len(set(m) - set(s))} rows missing, {len(set(s) - set(m))} rows extra")
    changed = [k for k in set(m) & set(s) if m[k][0] != s[k][0]]
    if changed:
        out.append(f"{part.table}: {len(changed)} rows with another text (first: {sorted(changed)[:5]})")
    vec = [k for k in set(m) & set(s) if m[k][0] == s[k][0] and m[k][1] != s[k][1]]
    if vec:
        out.append(f"{part.table}: {len(vec)} rows with another vector (first: {sorted(vec)[:5]})")
    return out


def _check_bm25(search) -> list[str]:
    """The keyword counts agree with themselves and with the vector tables."""
    out = []
    q = lambda sql: search.execute(sql).fetchall()  # noqa: E731
    for scope, table, key in (("summary", "policy_summaries", "policy_id"), ("clause", "policy_clauses", "id"),
                              ("glossary", "glossary_wordings", "id")):
        bad = q(f"""SELECT count(*) FROM (SELECT {key} AS id FROM {table}) a
                    FULL JOIN (SELECT id FROM bm25_docs WHERE scope = '{scope}') b ON a.id = b.id
                    WHERE a.id IS NULL OR b.id IS NULL""")
        if bad[0][0]:
            out.append(f"bm25 {scope}: {bad[0][0]} units without keyword counts or counts without a unit")
    bad = q("""SELECT count(*) FROM glossary_wordings w
               WHERE NOT EXISTS (SELECT 1 FROM policy_glossary g WHERE g.text_sha = w.text_sha)""")
    if bad[0][0]:
        out.append(f"glossary_wordings: {bad[0][0]} wordings no glossary entry has")
    bad = q("""SELECT count(*) FROM bm25_docs d
               LEFT JOIN (SELECT scope, id, sum(tf) AS n FROM bm25_postings GROUP BY scope, id) p USING (scope, id)
               WHERE d.len <> coalesce(p.n, 0)""")
    if bad[0][0]:
        out.append(f"bm25: {bad[0][0]} rows whose length is not the sum of their token counts")
    bad = q("""SELECT count(*) FROM bm25_terms t FULL JOIN
               (SELECT scope, term, count(*) AS df FROM bm25_postings GROUP BY scope, term) p USING (scope, term)
               WHERE t.df IS DISTINCT FROM p.df""")
    if bad[0][0]:
        out.append(f"bm25: {bad[0][0]} terms whose row count is wrong")
    bad = q("""SELECT count(*) FROM bm25_corpus c FULL JOIN
               (SELECT scope, count(*) AS n, sum(len) AS total_len FROM bm25_docs GROUP BY scope) d USING (scope)
               WHERE coalesce(c.n, 0) <> coalesce(d.n, 0) OR coalesce(c.total_len, 0) <> coalesce(d.total_len, 0)""")
    if bad[0][0]:
        out.append("bm25: the corpus totals do not match the rows")
    return out


# ---------------------------------------------------------------- command line
def main(argv: list[str] | None = None) -> int:
    import argparse, os, time
    import db
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["rebuild", "sync", "check", "embed"])
    ap.add_argument("--main-dsn", help="the main database (default: $DATABASE_URL)")
    ap.add_argument("--search-dsn", help="the vector database (default: $SEARCH_DATABASE_URL, else the main one)")
    a = ap.parse_args(argv)
    main_store, search_store = db.STORES["main"], db.STORES["search"]
    main_dsn = db.dsn_of(main_store, a.main_dsn)
    search_dsn = a.search_dsn or os.environ.get(search_store.env) or main_dsn

    from embedder import from_env
    embed = from_env().passages   # a local model loads only when something needs embedding

    t0 = time.time()
    with db.connect(main_dsn, autocommit=True) as m, db.connect(search_dsn, autocommit=True) as s:
        m.execute(f"SET search_path TO {main_store.schema}, public")
        open_search(s, search_store.schema)
        if a.action == "embed":
            print(f"embedded {embed_missing(m, embed)} texts")
        elif a.action == "rebuild":
            counts = rebuild(m, s, embed=embed)
            print(json.dumps(counts))
        elif a.action == "sync":
            print(f"applied {sync(m, s, embed=embed)} outbox entries")
        if a.action in ("rebuild", "sync", "check"):
            problems = check(m, s)
            for p in problems:
                print(f"  problem: {p}")
            print("check: main and search agree" if not problems else f"check: {len(problems)} problems")
            if problems:
                return 1
    print(f"{time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except IndexProblem as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
