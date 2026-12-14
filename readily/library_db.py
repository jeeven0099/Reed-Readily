"""The policy library in the main database (schema "readily"): add a policy version, retire a
policy, read the current library back.

What split_policies.py writes as files is kept here as rows:

    policies.jsonl     policies: one row per version of each policy, the current one marked
    chunks.jsonl       policy_clauses: each policy row's clauses and tables, in document order
    definitions.jsonl  policy_glossary: each policy row's own definitions, with their pages; the
                       merged glossary is built from the current rows when the library is loaded
    the vectors        embeddings: the text embedded, its model and its vector, by text hash

`load` returns the current library exactly as those files held it, so search, the definition
linking and the verdict prompt read the same thing whether it came from files or from here.
A new version of a policy supersedes the current one in the same transaction; old versions stay,
with their clauses and definitions, so an old verdict can still name the exact text it was shown.
"""
from __future__ import annotations

import hashlib, json
from dataclasses import dataclass, field
from datetime import date

import numpy as np

from split_policies import defines_of, merge_definitions

# policy row key -> its column; the keys of a policy row in the order the files write them
POLICY_COLUMNS = {"policy": "code", "title": "title", "department": "department", "section": "section",
                  "effective": "effective", "revised": "revised", "ceo_approval": "ceo_approval",
                  "applies": "lines_of_business", "applies_found": "applies_found", "file": "file_name",
                  "folder": "folder", "pages": "pages", "sections": "sections", "purpose": "purpose",
                  "outline": "outline", "attachments": "attachments", "references": "references",
                  "apls_cited": "apls_cited", "policies_cited": "policies_cited",
                  "revision_history": "revision_history", "in_scope": "in_scope"}
DATES = {"effective", "revised", "ceo_approval"}
JSON = {"sections", "outline", "attachments", "references", "revision_history"}
DERIVED = {"n_chunks", "defines"}       # worked out from the clauses and the glossary when loaded
# clause columns, in chunks.jsonl's terms; anything else a chunk carries is kept in policy_clauses.extra
CHUNK_COLUMNS = ("id", "policy", "label", "section", "kind", "text", "context_text", "page_start",
                 "page_end", "page_map", "words", "policies_cited", "apls_cited")


@dataclass
class Library:
    """The current library, as the files held it (policies and chunks in code order, then document order)."""
    policies: list[dict] = field(default_factory=list)
    chunks: list[dict] = field(default_factory=list)
    definitions: list[dict] = field(default_factory=list)   # the merged glossary
    chunk_shas: list[str] = field(default_factory=list)     # embed_sha of each chunk
    summary_shas: list[str | None] = field(default_factory=list)   # summary_sha of each policy
    reports: dict[str, dict] = field(default_factory=dict)  # split_report.json: by policy code
    tables: dict[str, list] = field(default_factory=dict)   # tables.json: grids by policy code, where it has any
    policy_ids: list[int] = field(default_factory=list)     # each policy's row id (policies.id)
    clause_ids: list[int] = field(default_factory=list)     # each chunk's row id (policy_clauses.id)


def _date(v) -> date | None:
    if not v:
        return None
    try:
        return date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def put_embeddings(conn, model: str, texts: list[str], vecs: np.ndarray) -> list[str]:
    """Store each (text, vector) once per model; returns the text hashes. A text already
    stored keeps its vector: the same model gives the same vector for the same text."""
    if len(texts) != len(vecs):
        raise ValueError("one vector per text")
    if not texts:
        return []
    vecs = np.asarray(vecs, dtype=np.float32)
    with conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE IF NOT EXISTS _emb_in (text text, vec real[])")
        cur.execute("TRUNCATE _emb_in")
        with cur.copy("COPY _emb_in (text, vec) FROM STDIN") as cp:
            for t, v in zip(texts, vecs):
                cp.write_row((t, v.tolist()))
        cur.execute("""INSERT INTO embeddings (model, text, vec)
                       SELECT DISTINCT ON (text) %s, text, vec FROM _emb_in
                       ON CONFLICT (model, text_sha) DO NOTHING""", [model])
        cur.execute("TRUNCATE _emb_in")
    return [text_sha(t) for t in texts]


def text_sha(t: str) -> str:
    """The key of an embedded text: the same as the database's text_sha()."""
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def get_vectors(conn, model: str, shas: list[str]) -> np.ndarray:
    """The vectors for these text hashes, in this order (n x dims, float32)."""
    rows = dict(conn.execute("SELECT text_sha, vec FROM embeddings WHERE model = %s AND text_sha = ANY(%s)",
                             [model, list(set(shas))]).fetchall())
    missing = [s for s in shas if s not in rows]
    if missing:
        raise KeyError(f"{len(missing)} texts have no {model} vector, e.g. {missing[0]}")
    return np.array([rows[s] for s in shas], dtype=np.float32)


def glossary_entry(piece: dict) -> tuple[str, str]:
    """(term, definition) of a definition piece, whose text is "term: definition"."""
    term, _, d = piece["text"].partition(": ")
    return term.strip(), d.strip()


def add_policy(conn, row: dict, pieces: list[dict], *, model: str, summary: tuple[str, np.ndarray] | None,
               clause_vecs: np.ndarray, added_by: str, file_sha256: str | None = None,
               tables: list | None = None, split_report: dict | None = None) -> int:
    """Make this policy row the current version of its policy; the version it replaces becomes
    superseded. pieces: what split_policy returns for it, in document order: clauses and tables go
    to policy_clauses, definitions to policy_glossary. clause_vecs: the vector of each clause's
    context_text, in order. summary: (text, vector) of what the policy is about
    (build_index.policy_summary). tables, split_report: what split_policy reported about the
    file (its tables read whole, what it rejected or warned about). Returns the new row's id."""
    code = row["policy"]
    if any(c["policy"] != code for c in pieces):
        raise ValueError(f"every piece must belong to {code}")
    clauses = [c for c in pieces if c["kind"] != "definition"]
    terms = [c for c in pieces if c["kind"] == "definition"]
    conn.execute("UPDATE policies SET status = 'superseded' WHERE code = %s AND status = 'current'", [code])
    version = conn.execute("SELECT coalesce(max(version), 0) + 1 FROM policies WHERE code = %s",
                           [code]).fetchone()[0]
    summary_sha = put_embeddings(conn, model, [summary[0]], summary[1][None, :])[0] if summary else None
    extra = {k: v for k, v in row.items() if k not in POLICY_COLUMNS and k not in DERIVED}
    if "n_chunks" in row and row["n_chunks"] != len(pieces):
        extra["n_chunks"] = row["n_chunks"]      # kept as written when it does not count the pieces
    cols = list(POLICY_COLUMNS.values())
    vals = []
    for k in POLICY_COLUMNS:
        v = row.get(k)
        if k in DATES:
            v = _date(v)
        elif k in JSON:
            v = json.dumps(v or [], ensure_ascii=False)
        elif k in ("applies", "apls_cited", "policies_cited"):
            v = v or []
        elif k == "title":
            v = v or code
        elif k == "purpose":
            v = v or ""
        vals.append(v)
    pid = conn.execute(
        f"""INSERT INTO policies (version, status, {', '.join('"references"' if c == 'references' else c for c in cols)},
                                  file_sha256, tables, split_report, summary_sha, extra, added_by)
            VALUES (%s, 'current', {', '.join(['%s'] * len(cols))}, %s, %s, %s, %s, %s, %s) RETURNING id""",
        [version, *vals, file_sha256, json.dumps(tables or [], ensure_ascii=False),
         json.dumps(split_report or {}, ensure_ascii=False), summary_sha,
         json.dumps(extra, ensure_ascii=False), added_by]).fetchone()[0]
    shas = put_embeddings(conn, model, [c["context_text"] for c in clauses], clause_vecs)
    with conn.cursor() as cur:
        with cur.copy("""COPY policy_clauses (policy_id, piece_id, ord, label, section, kind, text, context_text,
                                              page_start, page_end, page_map, words, policies_cited, apls_cited,
                                              embed_sha, extra) FROM STDIN""") as cp:
            for n, (c, s) in enumerate(zip(clauses, shas)):
                cx = {k: v for k, v in c.items() if k not in CHUNK_COLUMNS}
                cp.write_row((pid, c["id"], n, c["label"], c["section"], c["kind"], c["text"], c["context_text"],
                              c["page_start"], c["page_end"], json.dumps(c.get("page_map", [])), c["words"],
                              c.get("policies_cited") or [], c.get("apls_cited") or [], s,
                              json.dumps(cx, ensure_ascii=False)))
        with cur.copy("""COPY policy_glossary (policy_id, ord, term, definition, page_start, page_end, apls_cited)
                         FROM STDIN""") as cp:
            for n, c in enumerate(terms):
                cp.write_row((pid, n, *glossary_entry(c), c["page_start"], c["page_end"], c.get("apls_cited") or []))
    return pid


def retire_policy(conn, code: str) -> int | None:
    """The current version of the policy is retired (no longer searched or shown). Returns its row id."""
    r = conn.execute("UPDATE policies SET status = 'retired' WHERE code = %s AND status = 'current' RETURNING id",
                     [code]).fetchone()
    return r[0] if r else None


def glossary_pieces(conn) -> list[dict]:
    """The current policies' definitions as split_policy pieces (policy code order, then glossary
    order), each with its row id: what merge_definitions builds the glossary from."""
    return [{"kind": "definition", "glossary_id": gid, "policy": code, "text": f"{term}: {defn}",
             "page_start": p0, "page_end": p1, "apls_cited": ac}
            for gid, code, term, defn, p0, p1, ac in conn.execute(
                """SELECT g.id, p.code, g.term, g.definition, g.page_start, g.page_end, g.apls_cited
                   FROM policy_glossary g JOIN policies p ON p.id = g.policy_id
                   WHERE p.status = 'current' ORDER BY p.code COLLATE "C", g.ord""").fetchall()]


def load(conn) -> Library:
    """The current library. Policies in code order (byte order, as the files sort them), each
    policy's clauses in document order, the glossary merged from the current policies' entries."""
    lib = Library()
    _, lib.definitions = merge_definitions(glossary_pieces(conn))
    defines = defines_of(lib.definitions)
    cols = list(POLICY_COLUMNS.values())
    for r in conn.execute(
            f"""SELECT {', '.join('p."references"' if c == 'references' else 'p.' + c for c in cols)},
                       p.id, p.summary_sha, p.extra, p.split_report, p.tables,
                       (SELECT count(*) FROM policy_clauses c WHERE c.policy_id = p.id)
                       + (SELECT count(*) FROM policy_glossary g WHERE g.policy_id = p.id)
                FROM policies p WHERE p.status = 'current' ORDER BY p.code COLLATE "C" """).fetchall():
        *vals, pid, sha, extra, report, tables, n = r
        row = {}
        for k, v in zip(POLICY_COLUMNS, vals):
            row[k] = v.isoformat() if k in DATES and v is not None else v
        row.update({k: v for k, v in extra.items() if k != "n_chunks"})
        row["n_chunks"] = extra.get("n_chunks", n)
        row["defines"] = defines.get(row["policy"], [])
        lib.policies.append(row)
        lib.policy_ids.append(pid)
        lib.summary_shas.append(sha)
        lib.reports[row["policy"]] = report
        if tables:
            lib.tables[row["policy"]] = tables
    for (cid, piece, code, label, section, kind, text, ctx, p0, p1, pmap, words, pc, ac, extra, sha) in conn.execute(
            """SELECT c.id, c.piece_id, p.code, c.label, c.section, c.kind, c.text, c.context_text, c.page_start,
                      c.page_end, c.page_map, c.words, c.policies_cited, c.apls_cited, c.extra, c.embed_sha
               FROM policy_clauses c JOIN policies p ON p.id = c.policy_id
               WHERE p.status = 'current'
               ORDER BY p.code COLLATE "C", c.ord""").fetchall():
        lib.chunks.append({"id": piece, "policy": code, "label": label, "section": section, "kind": kind,
                           "text": text, "context_text": ctx, "page_start": p0, "page_end": p1, "page_map": pmap,
                           "words": words, "policies_cited": pc, "apls_cited": ac, **extra})
        lib.chunk_shas.append(sha)
        lib.clause_ids.append(cid)
    return lib


# A change to which versions are current changes this: a version added (a new, higher id), one
# retired or superseded (fewer rows, a smaller sum), or an older one made current again (the sum).
LIBRARY_STAMP = "SELECT count(*), coalesce(max(id), 0), coalesce(sum(id), 0) FROM policies WHERE status = 'current'"


def stamp(conn) -> tuple[int, int, int]:
    """What the current library is, cheaply: equal stamps, the same current policy versions."""
    return tuple(conn.execute(LIBRARY_STAMP).fetchone())


def current_clause_ids(conn) -> dict[str, int]:
    """piece id -> the row id of its current clause version."""
    return dict(conn.execute(
        """SELECT c.piece_id, c.id FROM policy_clauses c JOIN policies p ON p.id = c.policy_id
           WHERE p.status = 'current'""").fetchall())
