"""Search in Postgres, measured on LegalBench-RAG: pgvector and BM25 in SQL against Readily today.

The target design (docs/ARCHITECTURE.md section 13) keeps a vector database: Postgres with pgvector,
an index that can be rebuilt from the source-of-truth database. It runs the whole search as one query:

  meaning    pgvector compares embeddings
  keywords   SQL computes BM25 from stored term counts and corpus statistics
  combined   SQL merges the rankings by RRF, with search.py's weights

The app server then adds the neighbours and fetches the text. This script measures what that costs in
quality and speed, on the questions, pieces and embeddings of legalbench_rag.py (run its embed stage
first). What it compares:

  vectors    numpy        exact cosine in memory (Readily today)
             pg-exact     pgvector without an index: an exact scan
             hnsw-ef200   pgvector HNSW (m=16, ef_construction=64, the defaults), ef_search=200: the
                          least that returns all 200 rows the fusion reads
             hnsw-ef400   the same index, ef_search=400
             ivf-p1       pgvector IVFFlat, lists = rows/1000 (pgvector's advice), probes=1
             ivf-p3       the same index, probes = sqrt(lists) (pgvector's advice)
  keywords   bm25s        Readily today
             sql-bm25     the same BM25 (Lucene variant, k1=1.5, b=0.75, Readily's tokeniser) computed
                          in SQL from term counts; checked against bm25s
             fts-rank     Postgres full-text search for reference: tsvector ('english'), the
                          question's words OR-ed, ranked by ts_rank
  readily+nbrs/numpy+<keywords>   today's fusion in Python with each keyword search, then neighbours
  sql/<vectors>                   the whole search as one SQL query (sql-bm25 and that vector setting),
                                  then neighbours: the target design as it would run

The keyword search replaces BM25 both on the pieces and in the document match (search.py's policy match).

Times are from one connection on this machine with the data in memory. They compare the options with
each other, not with a hosted database, where the network adds a few ms a query. Anything else
running on the machine slows every row alike.

Needs a Postgres server with the vector extension, and the psycopg driver (pip install
"psycopg[binary]"). The script creates and drops its own tables (lb_*): never point --dsn at a
database that matters.

  python -I readily/legalbench_pg.py --dsn "host=127.0.0.1 port=54329 user=bench dbname=postgres" \\
      --zip LegalBench-RAG.zip --cache DIR --share "privacy_qa=1,contractnli=1,cuad=0.67,maud=0.33"
"""
from __future__ import annotations

import argparse, json, math, statistics, sys, time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from legalbench_rag import KS, DATASETS, Ranker, doc_text, parse_share, rrf, score  # noqa: E402
from search import DEPTH, KEYWORD_WEIGHT, POLICY_WEIGHT, RRF_K  # noqa: E402
from textnorm import tokens  # noqa: E402

DIM = 1024
K1, B = 1.5, 0.75          # bm25s defaults, as build_index.py uses them
OR_QUERY = "replace(plainto_tsquery('english', %(t)s)::text, '&', '|')::tsquery"


def bm25_sql(scope: str) -> str:
    """BM25 (Lucene variant, as bm25s) over one scope ('p' pieces, 'd' documents): the question's
    tokens arrive as an array; a token that appears twice counts twice, as in bm25s."""
    return f"""
    SELECT p.id, sum(qt.n * ln(1 + (st.n - t.df + 0.5) / (t.df + 0.5))
                     * p.tf / (p.tf + {K1} * (1 - {B} + {B} * l.len / st.avgdl))) AS score
    FROM (SELECT term, count(*) AS n FROM unnest(%(toks)s::text[]) AS term GROUP BY term) qt
    JOIN lb_df t ON t.scope = '{scope}' AND t.term = qt.term
    JOIN lb_post p ON p.scope = '{scope}' AND p.term = qt.term
    JOIN lb_len l ON l.scope = '{scope}' AND l.id = p.id
    JOIN lb_stats st ON st.scope = '{scope}'
    GROUP BY p.id ORDER BY score DESC, p.id LIMIT {DEPTH}"""


def rr(col: str) -> str:
    return f"coalesce(1.0 / ({RRF_K} + {col}), 0)"


SQL_SEARCH = f"""
WITH dense AS (SELECT id, row_number() OVER (ORDER BY d, id) AS r FROM
               (SELECT id, emb <=> %(v)s::vector AS d FROM lb_pieces
                ORDER BY emb <=> %(v)s::vector LIMIT {DEPTH}) x),
kw AS (SELECT id, row_number() OVER (ORDER BY score DESC, id) AS r FROM ({bm25_sql('p')}) x),
ddense AS (SELECT id, row_number() OVER (ORDER BY emb <=> %(v)s::vector, id) AS r FROM lb_docs),
dkw AS (SELECT id, row_number() OVER (ORDER BY score DESC, id) AS r FROM ({bm25_sql('d')}) x),
dmatch AS (SELECT id, row_number() OVER (ORDER BY s DESC, id) AS r FROM
           (SELECT d.id, {rr('a.r')} + {rr('b.r')} AS s
            FROM lb_docs d LEFT JOIN ddense a USING (id) LEFT JOIN dkw b USING (id)) x)
SELECT p.id FROM lb_pieces p
  JOIN dmatch m ON m.id = p.doc
  LEFT JOIN dense a ON a.id = p.id
  LEFT JOIN kw b ON b.id = p.id
ORDER BY {rr('a.r')} + {KEYWORD_WEIGHT} * {rr('b.r')} + {POLICY_WEIGHT} / ({RRF_K} + m.r) DESC, p.id
LIMIT %(n)s
"""


def vec(v: np.ndarray) -> str:
    """pgvector's text form; repr of each float32 reads back as the same float32."""
    return "[" + ",".join(map(repr, v.tolist())) + "]"


def timed(cur, sql: str, args: dict) -> tuple[list, float]:
    t0 = time.perf_counter()
    cur.execute(sql, args)
    rows = cur.fetchall()
    return rows, (time.perf_counter() - t0) * 1000


def summary(ms: list[float]) -> dict:
    s = sorted(ms)
    return {"median_ms": round(statistics.median(s), 1), "p95_ms": round(s[int(0.95 * (len(s) - 1))], 1)}


def as_scores(ids: list[int], n: int) -> np.ndarray:
    """A ranked id list as a score array (higher is better), so rrf() treats it as search.py would."""
    out = np.zeros(n)
    out[ids] = np.arange(len(ids), 0, -1)
    return out


def full_order(top: list[int], n: int) -> np.ndarray:
    """A top list padded with every other id, for the neighbours step (which reads ranks < 50)."""
    rest = np.setdiff1d(np.arange(n), np.array(top, dtype=int))
    return np.concatenate([np.array(top, dtype=int), rest])


def fuse(rk: Ranker, dense: np.ndarray, kw: np.ndarray, ddense: np.ndarray, dkw: np.ndarray) -> np.ndarray:
    """search.py's ranking (legalbench_rag's "readily" variant), from four score arrays."""
    doc_rank = rrf(ddense) + rrf(dkw)
    doc_boost = POLICY_WEIGHT * rrf(doc_rank)[rk.chunk_doc]
    return np.argsort(-(rrf(dense) + KEYWORD_WEIGHT * rrf(kw) + doc_boost), kind="stable")


def load_tables(cur, rk: Ranker) -> dict:
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector")
    cur.execute("DROP TABLE IF EXISTS lb_pieces, lb_docs, lb_post, lb_len, lb_df, lb_stats")
    for t in ("lb_pieces", "lb_docs"):
        cur.execute(f"""CREATE TABLE {t} (id int PRIMARY KEY, doc int NOT NULL, body text NOT NULL,
                        emb vector({DIM}) NOT NULL,
                        tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED)""")
    pieces = [(i, int(rk.chunk_doc[i]), c["text"], rk.ce[i]) for i, c in enumerate(rk.chunks)]
    docs = [(i, i, doc_text(p, t), rk.de[i]) for i, (p, t) in enumerate(rk.docs.items())]
    for table, rows in (("lb_pieces", pieces), ("lb_docs", docs)):
        with cur.copy(f"COPY {table} (id, doc, body, emb) FROM STDIN") as cp:
            for i, d, body, e in rows:
                cp.write_row((i, d, body, vec(e)))
    # BM25: term counts per piece and document, tokenised by Readily's tokeniser (as bm25s is fed)
    cur.execute("""CREATE TABLE lb_post (scope char(1) NOT NULL, term text NOT NULL, id int NOT NULL,
                   tf int NOT NULL, PRIMARY KEY (scope, term, id))""")
    cur.execute("CREATE TABLE lb_len (scope char(1) NOT NULL, id int NOT NULL, len int NOT NULL, PRIMARY KEY (scope, id))")
    for scope, rows in (("p", pieces), ("d", docs)):
        with cur.copy("COPY lb_post (scope, term, id, tf) FROM STDIN") as cp:
            for i, _, body, _ in rows:
                for term, tf in Counter(tokens(body)).items():
                    cp.write_row((scope, term, i, tf))
        with cur.copy("COPY lb_len (scope, id, len) FROM STDIN") as cp:
            for i, _, body, _ in rows:
                cp.write_row((scope, i, len(tokens(body))))
    # corpus statistics, derived from the counts
    cur.execute("CREATE TABLE lb_df AS SELECT scope, term, count(*)::int AS df FROM lb_post GROUP BY scope, term")
    cur.execute("ALTER TABLE lb_df ADD PRIMARY KEY (scope, term)")
    cur.execute("CREATE TABLE lb_stats AS SELECT scope, count(*)::float8 AS n, avg(len)::float8 AS avgdl "
                "FROM lb_len GROUP BY scope")
    for t in ("lb_pieces", "lb_docs"):
        cur.execute(f"CREATE INDEX ON {t} USING gin (tsv)")
    for t in ("lb_pieces", "lb_docs", "lb_post", "lb_len", "lb_df", "lb_stats"):
        cur.execute(f"VACUUM ANALYZE {t}")
    cur.execute("SELECT (SELECT count(*) FROM lb_pieces), (SELECT count(*) FROM lb_docs)")
    assert cur.fetchone() == (len(pieces), len(docs))
    cur.execute("SELECT pg_total_relation_size('lb_post') + pg_total_relation_size('lb_len') "
                "+ pg_total_relation_size('lb_df'), pg_total_relation_size('lb_pieces')")
    bm25_bytes, pieces_bytes = cur.fetchone()
    return {"bm25_tables_mb": round(bm25_bytes / 2**20, 1), "pieces_table_mb": round(pieces_bytes / 2**20, 1)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dsn", required=True, help="a scratch Postgres database with pgvector")
    ap.add_argument("--zip", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--share", default="1")
    a = ap.parse_args()
    share = parse_share(a.share)
    import psycopg

    T0 = time.perf_counter()
    log = lambda msg: print(f"[{time.perf_counter() - T0:6.0f}s] {msg}", flush=True)
    rk = Ranker(a.zip, a.cache, share)
    n_p, n_d, nq, n = len(rk.chunks), len(rk.docs), len(rk.tests), max(KS)
    toks = [tokens(t["query"]) for t in rk.tests]
    log(f"{nq} questions, {n_p} pieces, {n_d} contracts")
    timing: dict[str, dict] = {}
    dense: dict[str, list[list[int]]] = {"numpy": []}
    ms = []
    for q in rk.qe:
        t0 = time.perf_counter()
        s = rk.ce @ q
        top = np.argpartition(-s, DEPTH)[:DEPTH]
        dense["numpy"].append([int(i) for i in top[np.argsort(-s[top], kind="stable")]])
        ms.append((time.perf_counter() - t0) * 1000)
    timing["vectors: numpy"] = summary(ms)
    kw = {"bm25s": []}
    ms = []
    for tk in toks:
        t0 = time.perf_counter()
        kw["bm25s"].append(rk.kw_chunks.scores(tk))
        ms.append((time.perf_counter() - t0) * 1000)
    timing["keywords: bm25s"] = summary(ms)
    dkw = {"bm25s": [rk.kw_docs.scores(tk) for tk in toks]}
    sql_top: dict[str, list[list[int]]] = {}
    plans: dict[str, bool] = {}

    with psycopg.connect(a.dsn, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SHOW server_version")
        pg_version = cur.fetchone()[0]
        sizes = load_tables(cur, rk)
        cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        pgv = cur.fetchone()[0]
        log(f"Postgres {pg_version}, pgvector {pgv}; tables loaded {sizes}")

        # ---- keyword searches in SQL
        bm_check = {"identical_top200": 0, "max_rel_diff": 0.0}
        for scope, size, store in (("p", n_p, kw), ("d", n_d, dkw)):
            got, ms = [], []
            for qi, tk in enumerate(toks):
                rows, took = timed(cur, bm25_sql(scope), {"toks": tk})
                got.append(rows)
                ms.append(took)
                if scope == "p":         # against bm25s, score by score
                    ref = kw["bm25s"][qi]
                    ref_top = [int(i) for i in np.argsort(-ref, kind="stable")[:DEPTH] if ref[i] > 0]
                    bm_check["identical_top200"] += [r[0] for r in rows] == ref_top
                    for i, s in rows:
                        bm_check["max_rel_diff"] = max(bm_check["max_rel_diff"], float(abs(s - ref[i]) / max(ref[i], 1e-9)))
            store["sql-bm25"] = [as_scores([r[0] for r in rows], size) for rows in got]
            if scope == "p":
                timing["keywords: sql-bm25"] = summary(ms)
        bm_check["identical_top200"] = f"{bm_check['identical_top200']}/{nq}"
        log(f"sql-bm25 done; against bm25s: {bm_check}")
        for table, size, store in (("lb_pieces", n_p, kw), ("lb_docs", n_d, dkw)):
            sql = (f"SELECT id FROM {table}, (SELECT {OR_QUERY} AS q) w WHERE tsv @@ w.q "
                   f"ORDER BY ts_rank(tsv, w.q) DESC, id LIMIT {DEPTH}")
            got, ms = [], []
            for t in rk.tests:
                rows, took = timed(cur, sql, {"t": t["query"]})
                got.append([r[0] for r in rows])
                ms.append(took)
            store["fts-rank"] = [as_scores(ids, size) for ids in got]
            if table == "lb_pieces":
                timing["keywords: fts-rank"] = summary(ms)
        log("fts-rank done")

        def run_setting(name: str, setup: list[str], index: str | None, extra: dict) -> None:
            for s in setup:
                cur.execute(s)
            sql = f"SELECT id FROM lb_pieces ORDER BY emb <=> %(v)s::vector LIMIT {DEPTH}"
            got, ms = [], []
            for q in rk.qe:
                rows, took = timed(cur, sql, {"v": vec(q)})
                got.append([r[0] for r in rows])
                ms.append(took)
            dense[name] = got
            timing[f"vectors: {name}"] = {**summary(ms), **extra}
            args0 = {"v": vec(rk.qe[0]), "toks": toks[0], "n": n}
            cur.execute("EXPLAIN " + SQL_SEARCH, args0)
            plan = "\n".join(r[0] for r in cur.fetchall())
            plans[name] = (index in plan) if index else ("Seq Scan on lb_pieces" in plan)
            got, ms = [], []
            for qi, q in enumerate(rk.qe):
                rows, took = timed(cur, SQL_SEARCH, {"v": vec(q), "toks": toks[qi], "n": n})
                got.append([r[0] for r in rows])
                ms.append(took)
            sql_top[name] = got
            timing[f"whole search in SQL: {name}"] = summary(ms)
            log(f"{name} done ({timing[f'vectors: {name}']['median_ms']} ms vectors, "
                f"{timing[f'whole search in SQL: {name}']['median_ms']} ms whole search; plan as meant: {plans[name]})")

        run_setting("pg-exact", [], None, {})

        cur.execute("SET maintenance_work_mem = '1GB'")      # pgvector's advice for index builds
        t0 = time.perf_counter()
        cur.execute("CREATE INDEX lb_hnsw ON lb_pieces USING hnsw (emb vector_cosine_ops)")
        build = round(time.perf_counter() - t0, 1)
        cur.execute("SELECT pg_relation_size('lb_hnsw')")
        extra = {"build_s": build, "index_mb": round(cur.fetchone()[0] / 2**20, 1)}
        log(f"HNSW built: {extra}")
        cur.execute("SET enable_seqscan = off")        # the table is small: make the planner use the index
        for ef in (200, 400):
            run_setting(f"hnsw-ef{ef}", [f"SET hnsw.ef_search = {ef}"], "lb_hnsw", extra)
        cur.execute("RESET enable_seqscan")
        cur.execute("DROP INDEX lb_hnsw")

        lists = max(1, round(n_p / 1000))
        t0 = time.perf_counter()
        cur.execute(f"CREATE INDEX lb_ivf ON lb_pieces USING ivfflat (emb vector_cosine_ops) WITH (lists = {lists})")
        build = round(time.perf_counter() - t0, 1)
        cur.execute("SELECT pg_relation_size('lb_ivf')")
        extra = {"build_s": build, "index_mb": round(cur.fetchone()[0] / 2**20, 1), "lists": lists}
        log(f"IVFFlat built: {extra}")
        cur.execute("SET enable_seqscan = off")
        for probes in (1, math.ceil(math.sqrt(lists))):
            run_setting(f"ivf-p{probes}", [f"SET ivfflat.probes = {probes}"], "lb_ivf", extra)
        cur.execute("RESET enable_seqscan")
        cur.execute("DROP TABLE lb_pieces, lb_docs, lb_post, lb_len, lb_df, lb_stats")

    # ---- agreement of each vector setting with exact search
    agree = {v: {f"top{k}": round(100 * float(np.mean([len(set(g[:k]) & set(e[:k])) / k
                                                       for g, e in zip(got, dense["numpy"])])), 1)
                 for k in (10, 64, 200)} for v, got in dense.items()}

    # ---- rankings
    results: dict[str, list] = {}
    for v in dense:
        results[f"meaning/{v}"] = [ids[:n] for ids in dense[v]]
    for k in kw:
        results[f"keyword/{k}"] = [list(np.argsort(-s, kind="stable")[:n]) for s in kw[k]]
    today = {}
    for k in kw:
        orders = [fuse(rk, rk.ce @ rk.qe[i], kw[k][i], rk.de @ rk.qe[i], dkw[k][i]) for i in range(nq)]
        today[k] = orders
        results[f"readily+nbrs/numpy+{k}"] = [{kk: rk.neighbours(o, kk) for kk in KS} for o in orders]
    for v, tops in sql_top.items():
        results[f"sql/{v}"] = [{kk: rk.neighbours(full_order(t, n_p), kk) for kk in KS} for t in tops]

    # the whole search in SQL against the same fusion in Python
    same = {}
    for v, tops in sql_top.items():
        for ref in ("bm25s", "sql-bm25"):
            same[f"sql/{v} vs numpy+{ref}"] = (
                f"{sum(list(map(int, o[:n])) == t for o, t in zip(today[ref], tops))}/{nq} identical top {n}, "
                f"{100 * np.mean([len(set(map(int, o[:n])) & set(t)) / n for o, t in zip(today[ref], tops)]):.1f}% overlap")

    spans = lambda ids: [(rk.chunks[int(i)]["doc"], rk.chunks[int(i)]["span"]) for i in ids]
    table = score({"tests": rk.tests,
                   "results": {v: [{k: spans(x) for k, x in r.items()} if isinstance(r, dict) else spans(r)
                                   for r in per_q] for v, per_q in results.items()}})

    print("\nRecall@k (precision@k), %, the four datasets weighted equally")
    print(f"{'':34}" + "".join(f"{'k=' + str(k):>15}" for k in KS))
    for v, rows in table.items():
        print(f"{v:<34}" + "".join(f"{rows[k]['ALL'][1]:>7.1f} ({rows[k]['ALL'][0]:>4.1f})" for k in KS))
    print("\nRecall@8 per dataset, %")
    for v, rows in table.items():
        print(f"{v:<34}" + "".join(f"{d:>13} {rows[8][d][1]:5.1f}" for d in DATASETS))
    print("\nVector settings against exact search: share of the same pieces in the top k, %")
    for v, row in agree.items():
        print(f"{v:<34}" + "  ".join(f"{x}: {y:5.1f}" for x, y in row.items()))
    print("\nTime per question")
    for v, row in timing.items():
        print(f"{v:<40}" + "  ".join(f"{x}: {y}" for x, y in row.items()))
    print(f"\nsql-bm25 against bm25s: {bm_check}")
    print(f"Plans use the intended scan: {plans}")
    print(f"Storage: {sizes}")
    print("Whole search in SQL against the fusion in Python:")
    for x, y in same.items():
        print(f"  {x}: {y}")
    tag = "_".join(f"{d}{share[d]:g}" for d in DATASETS)
    (a.cache / f"results_pg_{tag}.json").write_text(json.dumps(
        {"share": share, "questions": nq, "chunks": n_p, "postgres": pg_version, "pgvector": pgv,
         "table": table, "agreement": agree, "timing": timing, "bm25_check": bm_check, "plans": plans,
         "storage": sizes, "sql_vs_python": same}, indent=1))


if __name__ == "__main__":
    main()
