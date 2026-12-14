"""Policies tab: the library of P&Ps the search reads, and adding, replacing or retiring one.

On Postgres (DATABASE_URL set) the library is the main database: the tab browses the current
policy versions as the search reads them (search_pg.PgSearcher.current_library), its change list is
the main journal, and saving or retiring a policy is policy_ingest.apply / retire (one transaction
with a journal entry and an outbox entry) followed by search_db.sync, which brings the vector
database up to date. A background worker (start_worker) applies any change still waiting in the
outbox: one whose update failed, one saved by another process, one waiting at start-up. Only the uploaded PDFs stay on disk (library/pdfs). Without DATABASE_URL, the
files below.

The library lives in the app's data folder (READILY_DATA/library), so policies Alex adds
survive restarts. On first use it is copied from the built data (data/policies, data/index).

    library/policies/   chunks.jsonl, policies.jsonl, definitions.jsonl, split_report.json,
                        tables.json (each table's grid, to show it as a table)
    library/index/      the search index over them (build_index.py)
    library/pdfs/       PDFs Alex uploaded, by folder (GG/GG.1503_....pdf)
    library/staging/    an upload being previewed, and the next library while it is built
    library/changes.jsonl  one line per add / replace / retire

Adding or replacing a policy is local and free: the PDF is split into clauses
(split_policies.py), only the new clause texts are embedded (build_index.py reuses every
unchanged vector), and the new library replaces the old one in one step. Questionnaire
answers and Guide checks that read a policy changed after they ran are flagged, so Alex
knows which to run again.
"""
from __future__ import annotations

import collections, contextlib, json, os, re, shutil, sys, threading, time, uuid
from pathlib import Path

import guide_update as gu
import policy_ingest
from build_index import build, read_jsonl
from policy_ingest import PID, Split, diff_clauses, split_upload  # noqa: F401  (PID: server.py checks policy codes with it)
from split_policies import defines_of, expand_definitions, merge_definitions, text_sha, write_jsonl

LIB = gu.DATA / "library"
LIB_POL, LIB_IDX, LIB_PDF, STAGE = LIB / "policies", LIB / "index", LIB / "pdfs", LIB / "staging"
CHANGES = LIB / "changes.jsonl"
BASE_POL, BASE_IDX = gu.ROOT / "data" / "policies", gu.ROOT / "data" / "index"
ANALYST = "alex"   # who makes changes in the app, for the main journal (db_import.REVIEWER)
POL_FILES = ("chunks.jsonl", "policies.jsonl", "definitions.jsonl", "split_report.json", "tables.json")


# ---------------------------------------------------------------- library
def ensure_library() -> None:
    """Copy the built policies and index into the app's data folder the first time."""
    if (LIB_IDX / "meta.json").exists() and (LIB_POL / "policies.jsonl").exists():
        return
    with gu.LOCK:
        if (LIB_IDX / "meta.json").exists() and (LIB_POL / "policies.jsonl").exists():
            return
        tmp = LIB / f"seed-{uuid.uuid4().hex[:6]}"
        shutil.copytree(BASE_POL, tmp / "policies", ignore=shutil.ignore_patterns("*.tmp"))
        shutil.copytree(BASE_IDX, tmp / "index", ignore=shutil.ignore_patterns("parts"))
        for name in ("policies", "index"):
            if (LIB / name).exists():
                shutil.rmtree(LIB / name)
            (tmp / name).rename(LIB / name)
        shutil.rmtree(tmp, ignore_errors=True)


_SEARCHER = None
_CACHE: dict = {}
_STORES: dict = {}
_OPEN = threading.RLock()   # opening a database connection or the search (not gu.LOCK: loading the model takes a minute)
_SYNC = threading.Lock()    # one update of the vector database at a time in this process


# ---------------------------------------------------------------- the databases
def database() -> bool:
    """Whether the app runs on Postgres: DATABASE_URL is set (the main database; the search
    database is SEARCH_DATABASE_URL, else the same one). Without it, the files above."""
    return bool(os.environ.get("DATABASE_URL"))


def store(name: str):
    """The app's shared connection to the main database or the vector database (db.Shared)."""
    if name not in _STORES:
        import db
        with _OPEN:
            if name not in _STORES:
                dsn = (os.environ.get("SEARCH_DATABASE_URL") or os.environ.get("DATABASE_URL")) if name == "search" else None
                _STORES[name] = db.Shared(name, dsn)
    return _STORES[name]


def start() -> None:
    """At start-up, on Postgres: Reed's saved answers and spend go to the main database, and the
    worker that keeps the vector database up to date starts."""
    if database():
        import llm
        llm.use_store(llm.PgStore(store("main")))
        start_worker()


def searcher():
    """The one search object the app uses (the first time: loads the embedding model). On
    Postgres: search_pg.PgSearcher, which sees a policy added or retired in main by its next search."""
    global _SEARCHER
    if _SEARCHER is None:
        with _OPEN:
            if _SEARCHER is None:
                if database():
                    from search_pg import PgSearcher
                    _SEARCHER = PgSearcher(store("main"), store("search"))
                else:
                    ensure_library()
                    from search import Searcher
                    _SEARCHER = Searcher(LIB_IDX, LIB_POL)
    return _SEARCHER


@contextlib.contextmanager
def _own(name: str):
    """A connection of its own to the main or vector database, for a write: a transaction on the
    shared connection would take in the searches other threads run on it meanwhile."""
    import db
    shared = store(name)
    c = db.connect(shared.dsn, autocommit=True)
    try:
        db.search_path(c, shared.store)
        yield c
    finally:
        c.close()


def _library():
    """On Postgres: the current library, reloaded when a policy was added, replaced or retired."""
    return searcher().current_library()


def _local(at) -> str:
    """A database time as the app's other times are written (this machine's clock, to the second)."""
    return at.astimezone().strftime("%Y-%m-%d %H:%M:%S")


def definitions():
    from verdict_prompt import Definitions
    if database():
        return Definitions(terms=searcher().defined_terms)
    ensure_library()
    return Definitions(LIB_POL)


def _cached(name: str) -> list[dict]:
    """A library file, re-read only when it changes."""
    ensure_library()
    f = LIB_POL / name
    key = (name, f.stat().st_mtime_ns)
    if _CACHE.get(name, (None,))[0] != key:
        _CACHE[name] = (key, read_jsonl(f))
    return _CACHE[name][1]


def policies() -> dict[str, dict]:
    if database():
        return {p["policy"]: p for p in _library().policies}
    return {p["policy"]: p for p in _cached("policies.jsonl")}


def _by_policy(chunks: list[dict]) -> dict[str, list[dict]]:
    by = collections.defaultdict(list)
    for c in chunks:
        by[c["policy"]].append(c)
    return by


def chunks_by_policy() -> dict[str, list[dict]]:
    if database():
        lib = _library()
        if _CACHE.get("by", (None,))[0] is not lib:
            _CACHE["by"] = (lib, _by_policy(lib.chunks))
        return _CACHE["by"][1]
    key = ("by", (LIB_POL / "chunks.jsonl").stat().st_mtime_ns if (LIB_POL / "chunks.jsonl").exists() else 0)
    if _CACHE.get("by", (None,))[0] != key:
        _CACHE["by"] = (key, _by_policy(_cached("chunks.jsonl")))
    return _CACHE["by"][1]


def tables() -> dict[str, list[dict]]:
    """Table grids by policy. A library made before grids were kept has no tables.json: the
    built one is used, and policy_view shows a grid only while its pieces' text still matches."""
    if database():
        return _library().tables
    ensure_library()
    f = LIB_POL / "tables.json"
    return gu._read(f if f.exists() else BASE_POL / "tables.json", {})


def _tables_of(pid: str, chunks: list[dict]) -> list[dict]:
    have = {c["id"]: text_sha(c["text"]) for c in chunks}
    return [{"label": t["label"], "page": t["page"], "header": t["header"], "rows": t["rows"],
             "pieces": [{"id": x["id"], "rows": x["rows"]} for x in t["pieces"]]}
            for t in tables().get(pid) or []
            if t["pieces"] and all(have.get(x["id"]) == x["sha"] for x in t["pieces"])]


def titles() -> dict[str, str]:
    return {k: p.get("title", "") for k, p in policies().items()}


def changes() -> list[dict]:
    """Every add, replace and retire, oldest first."""
    if database():
        return [_change(at, code, action, d) for at, code, action, d in store("main").execute(
            "SELECT at, item, action, detail FROM journal WHERE tab = 'policies' ORDER BY at, id").fetchall()]
    if not CHANGES.exists():
        return []
    return [json.loads(x) for x in CHANGES.read_text(encoding="utf-8").splitlines() if x.strip()]


def _change(at, code: str, action: str, d: dict) -> dict:
    """A main journal entry as the change list shows it. affected: the answers and checks marked
    to run again (the database's rechecks, or the count the app recorded)."""
    return {"policy": code, "action": action, "at": _local(at), "title": d.get("title"),
            "old": d.get("old"), "new": d.get("new"), "clauses": d.get("clauses") or {},
            "affected": d.get("affected", (d.get("rechecks") or {}).get("flagged", 0)),
            "note": d.get("note") or ""}


# ---------------------------------------------------------------- what used a policy
def _read_policies(rec: dict) -> set[str]:
    """Policies an answer or check read (clauses shown to Reed) or cited."""
    got = {c["id"].split(":")[0] for c in rec.get("clauses") or [] if c.get("id")}
    got |= {c["policy"] for c in rec.get("citations") or [] if c.get("policy")}
    return got


def changed_since(rec: dict, when: str | None, log: list[dict] | None = None) -> list[dict]:
    """Policy changes made after `when` to a policy this answer or check read."""
    log = changes() if log is None else log
    if not log:
        return []
    read = _read_policies(rec)
    out = {}
    for c in log:
        if c["policy"] in read and c["at"] > (when or ""):
            out[c["policy"]] = {"policy": c["policy"], "action": c["action"], "at": c["at"]}
    return list(out.values())


def uses(pid: str) -> dict:
    """Questionnaire answers and Guide checks that read or cited a policy."""
    if database():
        import answers_db
        return answers_db.uses(store("main"), pid)
    qs, gs = [], []
    for d in sorted(gu.DATA.joinpath("questionnaires").glob("*/answers.json")):
        m = gu._read(d.parent / "meta.json", {})
        hit = [{"n": a["n"], "cited": any(c.get("policy") == pid for c in a.get("citations") or [])}
               for a in gu._read(d, []) if pid in _read_policies(a)]
        if hit:
            qs.append({"id": d.parent.name, "title": m.get("title", d.parent.name), "items": hit})
    for d in sorted(gu.GUIDES.glob("*/checks.json")):
        m = gu._read(d.parent / "meta.json", {})
        hit = [{"id": rid, "cited": any(c.get("policy") == pid for c in c_.get("citations") or [])}
               for rid, c_ in gu._read(d, {}).items() if pid in _read_policies(c_)]
        if hit:
            gs.append({"id": d.parent.name, "title": m.get("title", d.parent.name), "items": hit})
    n = sum(len(x["items"]) for x in qs + gs)
    return {"questionnaires": qs, "guides": gs, "count": n}


# ---------------------------------------------------------------- views
def list_view() -> dict:
    by, log = chunks_by_policy(), changes()
    last = {c["policy"]: c for c in log}
    rows = []
    for pid, p in sorted(policies().items()):
        rows.append({"policy": pid, "title": p.get("title"), "folder": p.get("folder"),
                     "department": p.get("department"), "revised": p.get("revised"),
                     "effective": p.get("effective"), "pages": p.get("pages"), "file": p.get("file"),
                     "clauses": len(by.get(pid, [])), "change": last.get(pid)})
    if database():
        at = store("search").execute("SELECT max(indexed_at) FROM indexed").fetchone()[0]
        clauses, built = sum(len(v) for v in by.values()), _local(at)[:16] if at else None
        waiting = index_waiting()
    else:
        meta = json.loads((LIB_IDX / "meta.json").read_text())
        clauses, built = meta.get("chunks"), meta.get("built")
        waiting = {"pending": 0, "error": None}
    return {"policies": rows, "changes": log[::-1],
            "counts": {"policies": len(rows), "clauses": clauses,
                       "folders": len({r["folder"] for r in rows})},
            "index_built": built, "index_waiting": waiting}


def policy_view(pid: str) -> dict:
    p = policies().get(pid)
    if not p:
        raise KeyError(pid)
    if database():
        lib = _library()
        defs, report = {d["id"]: d for d in lib.definitions}, lib.reports.get(pid) or {}
    else:
        defs = {d["id"]: d for d in _cached("definitions.jsonl")}
        report = gu._read(LIB_POL / "split_report.json", {}).get(pid, {})
    mine = chunks_by_policy().get(pid, [])
    return {"policy": p,
            "clauses": [{"id": c["id"], "label": c["label"], "section": c["section"], "kind": c["kind"],
                         "pages": [c["page_start"], c["page_end"]], "words": c["words"], "text": c["text"]}
                        for c in mine],
            "tables": _tables_of(pid, mine),
            "definitions": [{"term": defs[i]["term"], "definition": defs[i]["definition"]}
                            for i in p.get("defines") or [] if i in defs],
            "warnings": report.get("warnings") or [], "coverage": report.get("coverage"),
            "changes": [c for c in changes() if c["policy"] == pid][::-1],
            "uses": uses(pid), "has_pdf": _pdf_path(p) is not None}


def _pdf_path(p: dict) -> Path | None:
    f = LIB_PDF / (p.get("folder") or "") / (p.get("file") or "")
    return f if p.get("file") and f.is_file() else None


def pdf_of(pid: str) -> Path | None:
    p = policies().get(pid)
    return _pdf_path(p) if p else None


# ---------------------------------------------------------------- add or replace: preview
def _safe_name(name: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name or "policy").stem).strip("._") or "policy"
    return stem[:100] + ".pdf"


def preview(pdf: bytes, filename: str) -> dict:
    """Split an uploaded P&P and compare it with the version in the library. Changes nothing."""
    if not database():
        ensure_library()
    token = uuid.uuid4().hex[:12]
    d = STAGE / token
    d.mkdir(parents=True)
    path = d / _safe_name(filename)
    path.write_bytes(pdf)
    try:   # the same reading and checks as an upload into the database
        up = split_upload(path)
    except ValueError:
        shutil.rmtree(d, ignore_errors=True)
        raise
    pol, chunks, diag = up.policy, up.chunks, up.diag
    evidence = up.evidence
    pid = pol["policy"]
    none = {"questionnaires": [], "guides": [], "count": 0}
    if database():
        r = policy_ingest.preview(store("main"), up)
        if r["same_file"]:   # apply would refuse it: say so now
            shutil.rmtree(d, ignore_errors=True)
            raise policy_ingest.Refused(f"This file is already version {r['current']['version']} of {pid}, "
                                        "the current one. Nothing was changed.")
        _stage(d, up, path)
        return {"token": token, **r, "uses": uses(pid) if r["current"] else none}
    cur = policies().get(pid)
    old = chunks_by_policy().get(pid, [])
    diff = diff_clauses(old, evidence) if cur else None
    _stage(d, up, path)
    older = bool(cur and cur.get("revised") and pol.get("revised") and pol["revised"] < cur["revised"])
    identical = bool(diff) and not (diff["added"] or diff["removed"] or diff["changed"])
    return {"token": token, "action": "replace" if cur else "add", "policy": pid, "title": pol.get("title"),
            "revised": pol.get("revised"), "effective": pol.get("effective"), "applies": pol.get("applies"),
            "pages": pol.get("pages"), "file": pol.get("file"), "clauses": len(evidence),
            "definitions": sum(1 for c in chunks if c["kind"] == "definition"),
            "warnings": diag.get("warnings") or [], "coverage": diag.get("coverage"),
            "current": {"title": cur.get("title"), "revised": cur.get("revised"), "file": cur.get("file"),
                        "clauses": len(old)} if cur else None,
            "diff": diff, "older": older, "identical": identical,
            "uses": uses(pid) if cur else none}


def _stage(d: Path, up: Split, pdf: Path) -> None:
    gu._write(d / "split.json", {"policy": up.policy, "chunks": up.chunks, "diag": up.diag,
                                 "file_sha256": up.file_sha256, "pdf": pdf.name,
                                 "made": time.strftime("%Y-%m-%d %H:%M:%S")})


def _staged(token: str) -> dict:
    s = gu._read(STAGE / token / "split.json", None) if re.fullmatch(r"[0-9a-f]{12}", token or "") else None
    if not s:
        raise ValueError("That upload is no longer waiting. Upload the PDF again.")
    return s


# ---------------------------------------------------------------- add, replace, retire
def _rebuild(pid: str, new_policy: dict | None, new_chunks: list[dict], diag: dict | None, progress) -> dict:
    """Write the library with `pid` replaced by new_policy/new_chunks (or removed), rebuild
    the index next to it, then swap it in. Returns the build meta."""
    global _SEARCHER
    ensure_library()
    work = STAGE / f"build-{uuid.uuid4().hex[:8]}"
    (work / "policies").mkdir(parents=True)
    chunks = read_jsonl(LIB_POL / "chunks.jsonl")
    pols = read_jsonl(LIB_POL / "policies.jsonl")
    defs = read_jsonl(LIB_POL / "definitions.jsonl")
    report = gu._read(LIB_POL / "split_report.json", {})
    grids = tables()

    evidence = [c for c in new_chunks if c["kind"] != "definition"]
    at = next((i for i, c in enumerate(chunks) if c["policy"] == pid), None)
    kept = [c for c in chunks if c["policy"] != pid]
    if at is None:   # a new policy goes in policy-number order
        at = next((i for i, c in enumerate(kept) if c["policy"] > pid), len(kept))
    chunks = kept[:at] + evidence + kept[at:]

    pols = [p for p in pols if p["policy"] != pid]
    if new_policy:
        i = next((k for k, p in enumerate(pols) if p["policy"] > pid), len(pols))
        pols.insert(i, new_policy)
    pieces = expand_definitions(defs, pid) + [c for c in new_chunks if c["kind"] == "definition"]
    _, defs = merge_definitions(pieces)
    defines = defines_of(defs)
    for p in pols:
        p["defines"] = defines.get(p["policy"], [])
    report.pop(pid, None)
    grids.pop(pid, None)
    if diag is not None:
        diag = dict(diag)
        if diag.get("tables"):
            grids[pid] = diag.pop("tables")
        diag.pop("tables", None)
        report[pid] = diag

    write_jsonl(work / "policies" / "chunks.jsonl", chunks)
    write_jsonl(work / "policies" / "policies.jsonl", pols)
    write_jsonl(work / "policies" / "definitions.jsonl", defs)
    (work / "policies" / "split_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                                         encoding="utf-8")
    (work / "policies" / "tables.json").write_text(json.dumps(grids, indent=1, ensure_ascii=False), encoding="utf-8")
    progress(message="Updating the search index (only new or changed clauses are embedded)")
    shutil.copytree(LIB_IDX, work / "index", ignore=shutil.ignore_patterns("parts"))
    old = _SEARCHER
    from embedder import local_model
    model = local_model(old.embedder) if old is not None else None   # reuse a model already loaded here
    def plain(m: str) -> None:
        if m.startswith("loading "):
            m = "Loading the search model (about a minute the first time)"
        elif m.startswith("keyword indexes"):
            m = "Rebuilding the keyword index"
        progress(message=m)
    meta = build(work / "policies", work / "index", model=model, log=plain)

    progress(message="Switching the search to the new library")
    with gu.LOCK:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        retired = LIB / f"old-{stamp}"
        retired.mkdir()
        LIB_POL.rename(retired / "policies")
        LIB_IDX.rename(retired / "index")
        (work / "policies").rename(LIB_POL)
        (work / "index").rename(LIB_IDX)
        _CACHE.clear()
        _SEARCHER = None
    shutil.rmtree(retired, ignore_errors=True)
    shutil.rmtree(work, ignore_errors=True)
    if old is not None:   # load the new search now, reusing the embedder, so the next question is quick
        from search import Searcher
        _SEARCHER = Searcher(LIB_IDX, LIB_POL, embedder=old.embedder)
    return meta


def _log(entry: dict) -> None:
    LIB.mkdir(parents=True, exist_ok=True)
    with gu.LOCK, open(CHANGES, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def apply(token: str, note: str, progress) -> dict:
    """Add or replace the previewed policy."""
    if database():
        return _apply_db(token, note, progress)
    d = STAGE / token
    s = _staged(token)
    pol, chunks = s["policy"], s["chunks"]
    pid = pol["policy"]
    cur = policies().get(pid)
    old = chunks_by_policy().get(pid, [])
    evidence = [c for c in chunks if c["kind"] != "definition"]
    diff = diff_clauses(old, evidence) if cur else None
    affected = uses(pid)["count"] if cur else 0
    progress(total=0, message=f"Adding {pid} to the library")
    meta = _rebuild(pid, pol, chunks, s["diag"], progress)
    (LIB_PDF / pol["folder"]).mkdir(parents=True, exist_ok=True)
    shutil.move(str(d / s["pdf"]), str(LIB_PDF / pol["folder"] / s["pdf"]))
    shutil.rmtree(d, ignore_errors=True)
    at = time.strftime("%Y-%m-%d %H:%M:%S")
    counts = {k: len(v) for k, v in diff.items() if k != "same"} if diff else {"added": len(evidence)}
    entry = {"policy": pid, "action": "replaced" if cur else "added", "at": at, "title": pol.get("title"),
             "old": {"revised": cur.get("revised"), "file": cur.get("file"), "clauses": len(old)} if cur else None,
             "new": {"revised": pol.get("revised"), "file": pol.get("file"), "clauses": len(evidence)},
             "clauses": counts, "affected": affected, "note": note}
    _log(entry)
    gu.journal({"tab": "policies", "item": pid, "question": pol.get("title"), "action": entry["action"],
                "revised": pol.get("revised"), "old_revised": (cur or {}).get("revised"), "clauses": counts,
                "affected": affected, "note": note})
    return {**entry, "index": {"clauses": meta["chunks"], "policies": meta["policies"]}}


def retire(pid: str, note: str, progress) -> dict:
    """Take a policy out of the search (it was retired or replaced by another number)."""
    if database():
        return _retire_db(pid, note, progress)
    cur = policies().get(pid)
    if not cur:
        raise KeyError(pid)
    old = chunks_by_policy().get(pid, [])
    affected = uses(pid)["count"]
    progress(total=0, message=f"Taking {pid} out of the library")
    meta = _rebuild(pid, None, [], None, progress)
    at = time.strftime("%Y-%m-%d %H:%M:%S")
    entry = {"policy": pid, "action": "retired", "at": at, "title": cur.get("title"),
             "old": {"revised": cur.get("revised"), "file": cur.get("file"), "clauses": len(old)}, "new": None,
             "clauses": {"removed": len(old)}, "affected": affected, "note": note}
    _log(entry)
    gu.journal({"tab": "policies", "item": pid, "question": cur.get("title"), "action": "retired",
                "old_revised": cur.get("revised"), "clauses": {"removed": len(old)}, "affected": affected,
                "note": note})
    return {**entry, "index": {"clauses": meta["chunks"], "policies": meta["policies"]}}


# ---------------------------------------------------------------- add, replace, retire on Postgres
def _apply_db(token: str, note: str, progress) -> dict:
    """Save the previewed policy in main (policy_ingest.apply: embeds only the texts main has no
    vector for, then one transaction), keep its PDF, and update the vector database."""
    d = STAGE / token
    s = _staged(token)
    if not s.get("file_sha256"):
        raise ValueError("That upload is no longer waiting. Upload the PDF again.")
    up = Split(s["policy"], s["chunks"], s["diag"], s["file_sha256"])
    pol, pid = up.policy, up.policy["policy"]
    affected = uses(pid)["count"] if pid in policies() else 0
    emb = searcher().embedder
    progress(total=0, message=f"Saving {pid} in the library (only new or changed clauses are embedded)")
    with _own("main") as main:
        entry = policy_ingest.apply(main, up, embed=emb.passages, by=ANALYST, note=note, model=emb.model)
    (LIB_PDF / pol["folder"]).mkdir(parents=True, exist_ok=True)
    shutil.move(str(d / s["pdf"]), str(LIB_PDF / pol["folder"] / s["pdf"]))
    shutil.rmtree(d, ignore_errors=True)
    return _indexed(entry, affected, progress)   # policy_ingest journaled it in main


def _retire_db(pid: str, note: str, progress) -> dict:
    if pid not in policies():
        raise KeyError(pid)
    affected = uses(pid)["count"]
    progress(total=0, message=f"Taking {pid} out of the library")
    with _own("main") as main:
        entry = policy_ingest.retire(main, pid, by=ANALYST, note=note)
    return _indexed(entry, affected, progress)   # policy_ingest journaled it in main


def _indexed(entry: dict, affected: int, progress) -> dict:
    """After a change saved in main: update the vector database, then the change as the page shows it.
    The change is saved either way: if the update fails, the worker retries it (outbox) and the
    result says so."""
    progress(message="Updating the vector database")
    notice = None
    try:
        sync_index()
    except Exception as e:  # noqa: BLE001  saved in main; the outbox keeps it for the worker
        notice = (f"{entry['policy']} is saved in the library, but the vector database could not be updated yet "
                  f"({type(e).__name__}: {e}). Reed retries it in the background; until then searches do not "
                  f"see this change.")
    lib = _library()
    at = time.strftime("%Y-%m-%d %H:%M:%S")
    out = {**entry, "at": at, "affected": affected,
           "index": {"clauses": len(lib.chunks), "policies": len(lib.policies)}}
    return {**out, "notice": notice} if notice else out


def sync_index(wait: float = 120.0) -> int:
    """Apply the changes waiting in main's outbox to the vector database (search_db.sync). Another
    process updating it at the same time is waited for. Returns how many were applied."""
    import search_db
    emb = searcher().embedder
    give_up = time.monotonic() + wait
    with _SYNC, _own("main") as main, _own("search") as search:
        while True:
            try:
                return search_db.sync(main, search, model=emb.model, embed=emb.passages, log=lambda m: None)
            except search_db.IndexProblem as e:
                if "another sync" not in str(e) or time.monotonic() > give_up:
                    raise
                time.sleep(2)


# ---------------------------------------------------------------- the worker
WORKER_EVERY = 60.0          # seconds between looks at the outbox
WORKER_MAX_WAIT = 1800.0     # after failures it waits longer, up to this
_WAKE = threading.Event()
_STOP = threading.Event()
_WORKER: threading.Thread | None = None


def index_waiting() -> dict:
    """The changes in main's outbox that the vector database does not have yet, and the last error."""
    n, err = store("main").execute(
        """SELECT count(*), (array_agg(last_error ORDER BY id) FILTER (WHERE last_error IS NOT NULL))[1]
             FROM outbox WHERE done_at IS NULL""").fetchone()
    return {"pending": n, "error": err}


def index_once() -> int:
    """One look at the outbox: apply what waits (loading the embedding model only then). Another
    process already applying it is left to finish. Returns how many were applied."""
    import search_db
    if not index_waiting()["pending"]:
        return 0
    try:
        return sync_index(wait=0)
    except search_db.IndexProblem as e:
        if "another sync" in str(e):
            return 0
        raise


def _work(every: float) -> None:
    fails = 0
    while not _STOP.is_set():
        try:
            done = index_once()
            if done:
                print(f"vector database: {done} change(s) applied", flush=True)
            fails = 0
        except Exception as e:  # noqa: BLE001  the worker keeps going; the outbox keeps the error
            fails += 1
            print(f"vector database update failed ({fails}): {type(e).__name__}: {e}", file=sys.stderr, flush=True)
        _WAKE.wait(min(every * 2 ** fails, WORKER_MAX_WAIT) if fails else every)
        _WAKE.clear()


def start_worker(every: float = WORKER_EVERY) -> None:
    """On Postgres: a background thread that applies main's outbox to the vector database. A change
    is normally applied right away by the page that saved it; the worker catches the ones that failed
    (the vector database was down), ones saved by another process, and ones waiting at start-up."""
    global _WORKER
    with _OPEN:
        if _WORKER is None or not _WORKER.is_alive():
            _STOP.clear()
            _WORKER = threading.Thread(target=_work, args=(every,), name="vector-database-worker", daemon=True)
            _WORKER.start()


def wake_worker() -> None:
    _WAKE.set()


def stop_worker(timeout: float = 30.0) -> None:
    """Stopping the app: let the worker finish what it is applying, then end it."""
    global _WORKER
    _STOP.set()
    _WAKE.set()
    if _WORKER is not None:
        _WORKER.join(timeout)
        _WORKER = None


def discard(token: str) -> None:
    if re.fullmatch(r"[0-9a-f]{12}", token or ""):
        shutil.rmtree(STAGE / token, ignore_errors=True)
