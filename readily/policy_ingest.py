"""Adding, replacing and retiring a P&P in the main database: what happens when Alex uploads one.

    split_upload(pdf)          read the PDF and check it is a Medi-Cal P&P with something to search
                               (the same checks the app's preview makes: one rule for both)
    preview(conn, split)       what applying it would change: new or replacing, clause by clause.
                               Changes nothing.
    apply(conn, split, ...)    embed only the texts the database has no vector for (clauses, summary,
                               glossary definitions), then in one transaction: the new policy
                               row (the old one superseded), its clauses and glossary, a journal
                               entry, and an outbox entry telling the vector database to index it. The very file already current is
                               refused: it would only add a copy.
    retire(conn, code, ...)    the policy leaves the library; its rows stay for old verdicts

When a version is replaced, answers citing a clause or definition whose wording is unchanged move
to the new version; answers citing one that changed or is gone are flagged for a recheck (both done
by the database when the transaction commits: db/main/0004_rechecks.sql). rechecks() counts both
with the database's own rule, so a preview says exactly what the upload will do.

Embedding is the slow part (embedder.py: the search model in this process; no API calls), so it runs before the transaction opens and a long embed never holds locks. The
transaction then takes a lock on the policy code, so two uploads of one policy cannot interleave.
"""
from __future__ import annotations

import hashlib, json, re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

import library_db as L
from build_index import MODEL, policy_summary
from split_policies import applies_medi_cal, split_policy

PID = re.compile(r"^[A-Z]{2,3}\.\d{4}[a-z]?$")
Embed = Callable[[list[str]], np.ndarray]   # texts -> unit vectors (n x dims), as build_index embeds


class Refused(ValueError):
    """The upload is not a P&P the library can hold; the message says why, for Alex."""


@dataclass
class Split:
    """An uploaded P&P, read and checked: what preview shows and apply writes."""
    policy: dict            # the policies.jsonl row (folder and file filled in)
    chunks: list[dict]      # clauses, tables and definitions, in document order
    diag: dict              # the split report, with "tables" (grids read whole)
    file_sha256: str

    @property
    def evidence(self) -> list[dict]:
        return [c for c in self.chunks if c["kind"] != "definition"]

    @property
    def definitions(self) -> list[dict]:
        return [c for c in self.chunks if c["kind"] == "definition"]


def split_upload(path: Path, file_name: str | None = None) -> Split:
    """Read an uploaded PDF as a CalOptima Health P&P. Raises Refused when it is not one the
    library holds: no policy number, not Medi-Cal, or no Policy/Procedure section to search."""
    path = Path(path)
    failed = None
    try:
        medi = applies_medi_cal(path)
        pol, chunks, diag = split_policy(path)
    except Exception as e:   # raised below, outside this block: a traceback kept alive here keeps a
        failed = type(e).__name__   # half-opened PDF locked on Windows, so the upload could not be deleted
    if failed:
        raise Refused(f"Could not read this PDF as a CalOptima Health P&P ({failed}).")
    if not PID.match(pol.get("policy") or ""):
        raise Refused("No policy number (like GG.1503) was found on page 1 or in the file name.")
    if medi is False or not pol.get("in_scope"):
        raise Refused(f"{pol['policy']} is not marked as applying to Medi-Cal (it applies to "
                      f"{', '.join(pol.get('applies') or []) or 'nothing ticked'}). The library holds Medi-Cal P&Ps only.")
    if not any(c["kind"] != "definition" for c in chunks):
        raise Refused("No Policy or Procedure section was found, so there is nothing to search.")
    pol["folder"] = re.match(r"[A-Z]{2,3}", pol["policy"]).group(0)
    pol["file"] = file_name or path.name
    return Split(pol, chunks, diag, hashlib.sha256(path.read_bytes()).hexdigest())


def diff_clauses(old: list[dict], new: list[dict]) -> dict:
    """Clause-by-clause comparison by label (II.F.3 ...)."""
    o = {c["label"]: c for c in old}
    n = {c["label"]: c for c in new}
    norm = lambda t: re.sub(r"\s+", " ", t).strip()   # noqa: E731
    added = [{"label": k, "text": n[k]["text"], "pages": [n[k]["page_start"], n[k]["page_end"]]}
             for k in n if k not in o]
    removed = [{"label": k, "text": o[k]["text"], "pages": [o[k]["page_start"], o[k]["page_end"]]}
               for k in o if k not in n]
    changed = [{"label": k, "old": o[k]["text"], "text": n[k]["text"], "pages": [n[k]["page_start"], n[k]["page_end"]]}
               for k in n if k in o and norm(o[k]["text"]) != norm(n[k]["text"])]
    return {"added": added, "removed": removed, "changed": changed,
            "same": sum(1 for k in n if k in o and norm(o[k]["text"]) == norm(n[k]["text"]))}


# ---------------------------------------------------------------- reading the current version
def current(conn, code: str) -> dict | None:
    """The current row of a policy: id, version, title, revised, file, and its clauses."""
    r = conn.execute("""SELECT id, version, title, revised, file_name, file_sha256 FROM policies
                        WHERE code = %s AND status = 'current'""", [code]).fetchone()
    if not r:
        return None
    clauses = [{"label": label, "text": text, "page_start": p0, "page_end": p1}
               for label, text, p0, p1 in conn.execute(
                   """SELECT label, text, page_start, page_end FROM policy_clauses
                      WHERE policy_id = %s ORDER BY ord""", [r[0]]).fetchall()]
    return {"id": r[0], "version": r[1], "title": r[2], "revised": r[3].isoformat() if r[3] else None,
            "file": r[4], "file_sha256": r[5], "clauses": clauses}


def rechecks(conn, policy_id: int, s: Split | None) -> dict:
    """What replacing policy row policy_id with the upload s (None: retiring it) does to the answers
    citing it: how many questions and guide rules move to the new version (every clause and
    definition they cite from it is unchanged) and how many are flagged for a recheck (one changed or
    is gone). Zero while the database holds the policy library alone (0001 without 0002)."""
    if conn.execute("SELECT to_regclass('questionnaire_questions') IS NULL").fetchone()[0]:
        return {"moved": 0, "flagged": 0}
    ev, defs = (s.evidence, [L.glossary_entry(d) for d in s.definitions]) if s else ([], [])
    moved, flagged = conn.execute(
        """SELECT count(*) FILTER (WHERE moves > 0 AND NOT flag), count(*) FILTER (WHERE flag)
           FROM recheck_plan(%s, %s, %s, %s, %s)""",
        [policy_id, [c["id"] for c in ev], [c["context_text"] for c in ev],
         [t for t, _ in defs], [d for _, d in defs]]).fetchone()
    return {"moved": moved, "flagged": flagged}


def preview(conn, s: Split) -> dict:
    """What applying this upload would do. Changes nothing."""
    pol = s.policy
    cur = current(conn, pol["policy"])
    diff = diff_clauses(cur["clauses"], s.evidence) if cur else None
    return {"action": "replace" if cur else "add", "policy": pol["policy"], "title": pol.get("title"),
            "revised": pol.get("revised"), "effective": pol.get("effective"), "applies": pol.get("applies"),
            "pages": pol.get("pages"), "file": pol.get("file"), "clauses": len(s.evidence),
            "definitions": len(s.definitions), "warnings": s.diag.get("warnings") or [],
            "coverage": s.diag.get("coverage"),
            "current": ({"version": cur["version"], "title": cur["title"], "revised": cur["revised"],
                         "file": cur["file"], "clauses": len(cur["clauses"])} if cur else None),
            "diff": diff,
            "older": bool(cur and cur["revised"] and pol.get("revised") and pol["revised"] < cur["revised"]),
            "identical": bool(diff) and not (diff["added"] or diff["removed"] or diff["changed"]),
            "same_file": bool(cur and cur["file_sha256"] == s.file_sha256),
            "rechecks": rechecks(conn, cur["id"], s) if cur else {"moved": 0, "flagged": 0}}


# ---------------------------------------------------------------- writing
def vectors_for(conn, texts: list[str], embed: Embed, model: str = MODEL) -> tuple[np.ndarray, int]:
    """A vector for each text: the stored one where the database has it, else newly embedded.
    Returns the vectors and how many were embedded."""
    shas = [L.text_sha(t) for t in texts]
    have = dict(conn.execute("SELECT text_sha, vec FROM embeddings WHERE model = %s AND text_sha = ANY(%s)",
                             [model, list(set(shas))]).fetchall())
    todo = list(dict.fromkeys(t for t, h in zip(texts, shas) if h not in have))
    if todo:
        new = np.asarray(embed(todo), dtype=np.float32)
        if new.shape[0] != len(todo):
            raise ValueError("the embedder returned the wrong number of vectors")
        have.update({L.text_sha(t): v for t, v in zip(todo, new)})
    return np.array([have[h] for h in shas], dtype=np.float32).reshape(len(texts), -1), len(todo)


def _lock(conn, code: str) -> None:
    conn.execute("SELECT pg_advisory_xact_lock(hashtext('policy:' || %s))", [code])


def apply(conn, s: Split, *, embed: Embed, by: str, note: str = "", model: str = MODEL) -> dict:
    """Add the upload as the policy's current version (a new row; the old one is superseded).
    Embedding happens first, outside the transaction; the rest commits together or not at all."""
    pol, evidence = s.policy, s.evidence
    code = pol["policy"]
    summary = policy_summary(pol)
    _refuse_same_file(current(conn, code), s)
    terms = list(dict.fromkeys(f"{t}: {d}" for t, d in map(L.glossary_entry, s.definitions)))
    texts = [c["context_text"] for c in evidence] + [summary] + terms
    vecs, n_new = vectors_for(conn, texts, embed, model)
    n = len(evidence)
    tables = s.diag.get("tables") or []
    report = {k: v for k, v in s.diag.items() if k != "tables"}
    with conn.transaction():
        _lock(conn, code)
        cur = current(conn, code)
        _refuse_same_file(cur, s)
        diff = diff_clauses(cur["clauses"], evidence) if cur else None
        hit = rechecks(conn, cur["id"], s) if cur else {"moved": 0, "flagged": 0}
        pid = L.add_policy(conn, pol, s.chunks, model=model, summary=(summary, vecs[n]), clause_vecs=vecs[:n],
                           added_by=by, file_sha256=s.file_sha256, tables=tables, split_report=report)
        L.put_embeddings(conn, model, terms, vecs[n + 1:])   # what the glossary is searched by
        version = conn.execute("SELECT version FROM policies WHERE id = %s", [pid]).fetchone()[0]
        counts = ({k: len(v) for k, v in diff.items() if k != "same"} if diff else {"added": len(evidence)})
        entry = {"policy": code, "action": "replaced" if cur else "added", "version": version,
                 "title": pol.get("title"),
                 "old": ({"version": cur["version"], "revised": cur["revised"], "file": cur["file"],
                          "clauses": len(cur["clauses"])} if cur else None),
                 "new": {"revised": pol.get("revised"), "file": pol.get("file"), "clauses": len(evidence),
                         "definitions": len(s.definitions)},
                 "clauses": counts, "rechecks": hit, "embedded": n_new, "note": note}
        _journal(conn, by, pid, code, entry)
        conn.execute("INSERT INTO outbox (topic, payload) VALUES ('index_version', %s)",
                     [json.dumps({"policy_id": pid, "code": code, "replaces": cur["id"] if cur else None})])
    return {**entry, "policy_id": pid}


def retire(conn, code: str, *, by: str, note: str = "") -> dict:
    """Take a policy out of the library (retired, or replaced by another number). Its rows stay."""
    with conn.transaction():
        _lock(conn, code)
        cur = current(conn, code)
        if not cur:
            raise KeyError(code)
        hit = rechecks(conn, cur["id"], None)
        L.retire_policy(conn, code)
        entry = {"policy": code, "action": "retired", "version": cur["version"], "title": cur["title"],
                 "old": {"version": cur["version"], "revised": cur["revised"], "file": cur["file"],
                         "clauses": len(cur["clauses"])},
                 "new": None, "clauses": {"removed": len(cur["clauses"])}, "rechecks": hit, "note": note}
        _journal(conn, by, cur["id"], code, entry)
        conn.execute("INSERT INTO outbox (topic, payload) VALUES ('unindex_version', %s)",
                     [json.dumps({"policy_id": cur["id"], "code": code})])
    return {**entry, "policy_id": cur["id"]}


def _refuse_same_file(cur: dict | None, s: Split) -> None:
    if cur and cur["file_sha256"] == s.file_sha256:
        raise Refused(f"This file is already version {cur['version']} of {s.policy['policy']}, the current one. "
                      "Nothing was changed.")


def _journal(conn, by: str, policy_id: int, code: str, entry: dict) -> None:
    conn.execute("""INSERT INTO journal (by, tab, policy_id, item, action, detail)
                    VALUES (%s, 'policies', %s, %s, %s, %s)""",
                 [by, policy_id, code, entry["action"],
                  json.dumps({k: v for k, v in entry.items() if k not in ("policy", "action")}, ensure_ascii=False)])


# ---------------------------------------------------------------- command line
def main(argv: list[str] | None = None) -> int:
    """python readily/policy_ingest.py add <pdf> [--note ...]     add or replace one P&P
       python readily/policy_ingest.py preview <pdf>              what adding it would change
       python readily/policy_ingest.py retire <code> [--note ...] take one out of the library
    The database is $DATABASE_URL unless --dsn is given; it is never printed. Embedding runs here,
    on this machine's CPU, with the search model; nothing is billed."""
    import argparse, sys
    import db
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=main.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["add", "preview", "retire"])
    ap.add_argument("target", help="the PDF (add, preview) or the policy code (retire)")
    ap.add_argument("--dsn", help="the main database (default: $DATABASE_URL)")
    ap.add_argument("--by", default="alex", help="who made the change, for the journal")
    ap.add_argument("--note", default="")
    a = ap.parse_args(argv)
    store = db.STORES["main"]
    with db.connect(db.dsn_of(store, a.dsn), autocommit=True) as conn:
        conn.execute(f"SET search_path TO {store.schema}, public")
        if a.action == "retire":
            out = retire(conn, a.target, by=a.by, note=a.note)
        else:
            try:
                s = split_upload(Path(a.target))
            except Refused as e:
                print(f"refused: {e}")
                return 1
            if a.action == "preview":
                out = preview(conn, s)
                out["diff"] = out["diff"] and {k: (v if isinstance(v, int) else [c["label"] for c in v])
                                               for k, v in out["diff"].items()}
            else:
                from embedder import from_env
                try:
                    _refuse_same_file(current(conn, s.policy["policy"]), s)   # before embedding anything
                    out = apply(conn, s, embed=from_env().passages, by=a.by, note=a.note)
                except Refused as e:
                    print(f"refused: {e}")
                    return 1
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
