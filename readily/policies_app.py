"""Policies tab: the library of P&Ps the search reads, and adding, replacing or retiring one.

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

import collections, json, re, shutil, time, uuid
from pathlib import Path

import guide_update as gu
from build_index import build, read_jsonl
from split_policies import applies_medi_cal, merge_definitions, split_policy, text_sha, write_jsonl

LIB = gu.DATA / "library"
LIB_POL, LIB_IDX, LIB_PDF, STAGE = LIB / "policies", LIB / "index", LIB / "pdfs", LIB / "staging"
CHANGES = LIB / "changes.jsonl"
BASE_POL, BASE_IDX = gu.ROOT / "data" / "policies", gu.ROOT / "data" / "index"
POL_FILES = ("chunks.jsonl", "policies.jsonl", "definitions.jsonl", "split_report.json", "tables.json")
PID = re.compile(r"^[A-Z]{2,3}\.\d{4}[a-z]?$")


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


def searcher():
    """The one search object the app uses (loads the embedding model the first time)."""
    global _SEARCHER
    if _SEARCHER is None:
        ensure_library()
        from search import Searcher
        _SEARCHER = Searcher(LIB_IDX, LIB_POL)
    return _SEARCHER


def definitions():
    from verdict_prompt import Definitions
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
    return {p["policy"]: p for p in _cached("policies.jsonl")}


def chunks_by_policy() -> dict[str, list[dict]]:
    key = ("by", (LIB_POL / "chunks.jsonl").stat().st_mtime_ns if (LIB_POL / "chunks.jsonl").exists() else 0)
    if _CACHE.get("by", (None,))[0] != key:
        by = collections.defaultdict(list)
        for c in _cached("chunks.jsonl"):
            by[c["policy"]].append(c)
        _CACHE["by"] = (key, by)
    return _CACHE["by"][1]


def tables() -> dict[str, list[dict]]:
    """Table grids by policy. A library made before grids were kept has no tables.json: the
    built one is used, and policy_view shows a grid only while its pieces' text still matches."""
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
    if not CHANGES.exists():
        return []
    return [json.loads(x) for x in CHANGES.read_text(encoding="utf-8").splitlines() if x.strip()]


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
    meta = json.loads((LIB_IDX / "meta.json").read_text())
    return {"policies": rows, "changes": log[::-1],
            "counts": {"policies": len(rows), "clauses": meta.get("chunks"),
                       "folders": len({r["folder"] for r in rows})},
            "index_built": meta.get("built")}


def policy_view(pid: str) -> dict:
    p = policies().get(pid)
    if not p:
        raise KeyError(pid)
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


def _diff(old: list[dict], new: list[dict]) -> dict:
    """Clause-by-clause comparison by label (II.F.3 ...)."""
    o = {c["label"]: c for c in old}
    n = {c["label"]: c for c in new}
    norm = lambda t: re.sub(r"\s+", " ", t).strip()
    added = [{"label": k, "text": n[k]["text"], "pages": [n[k]["page_start"], n[k]["page_end"]]}
             for k in n if k not in o]
    removed = [{"label": k, "text": o[k]["text"], "pages": [o[k]["page_start"], o[k]["page_end"]]}
               for k in o if k not in n]
    changed = [{"label": k, "old": o[k]["text"], "text": n[k]["text"], "pages": [n[k]["page_start"], n[k]["page_end"]]}
               for k in n if k in o and norm(o[k]["text"]) != norm(n[k]["text"])]
    return {"added": added, "removed": removed, "changed": changed,
            "same": sum(1 for k in n if k in o and norm(o[k]["text"]) == norm(n[k]["text"]))}


def preview(pdf: bytes, filename: str) -> dict:
    """Split an uploaded P&P and compare it with the version in the library. Changes nothing."""
    ensure_library()
    token = uuid.uuid4().hex[:12]
    d = STAGE / token
    d.mkdir(parents=True)
    path = d / _safe_name(filename)
    path.write_bytes(pdf)
    try:
        medi = applies_medi_cal(path)
        pol, chunks, diag = split_policy(path)
    except Exception as e:
        shutil.rmtree(d, ignore_errors=True)
        raise ValueError(f"Could not read this PDF as a CalOptima Health P&P ({type(e).__name__}).") from e
    problem = None
    if not PID.match(pol.get("policy") or ""):
        problem = "No policy number (like GG.1503) was found on page 1 or in the file name."
    elif medi is False or not pol.get("in_scope"):
        problem = (f"{pol['policy']} is not marked as applying to Medi-Cal (it applies to "
                   f"{', '.join(pol.get('applies') or []) or 'nothing ticked'}). The library holds Medi-Cal P&Ps only.")
    evidence = [c for c in chunks if c["kind"] != "definition"]
    if not problem and not evidence:
        problem = "No Policy or Procedure section was found, so there is nothing to search."
    if problem:
        shutil.rmtree(d, ignore_errors=True)
        raise ValueError(problem)
    pid = pol["policy"]
    pol["folder"] = re.match(r"[A-Z]{2,3}", pid).group(0)
    pol["file"] = path.name
    cur = policies().get(pid)
    old = chunks_by_policy().get(pid, [])
    diff = _diff(old, evidence) if cur else None
    gu._write(d / "split.json", {"policy": pol, "chunks": chunks, "diag": diag, "pdf": path.name,
                                 "made": time.strftime("%Y-%m-%d %H:%M:%S")})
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
            "uses": uses(pid) if cur else {"questionnaires": [], "guides": [], "count": 0}}


# ---------------------------------------------------------------- add, replace, retire
def _expand_definitions(defs: list[dict], drop: str | None) -> list[dict]:
    """Merged glossary entries back into per-policy pieces (minus one policy), for merge_definitions."""
    out = []
    for d in defs:
        for u in d["used_by"]:
            if u["policy"] == drop:
                continue
            out.append({"kind": "definition", "policy": u["policy"], "text": f"{d['term']}: {d['definition']}",
                        "page_start": u["page_start"], "page_end": u["page_end"],
                        "apls_cited": d.get("apls_cited") or []})
    return out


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
    pieces = _expand_definitions(defs, pid) + [c for c in new_chunks if c["kind"] == "definition"]
    _, defs = merge_definitions(pieces)
    defines = collections.defaultdict(list)
    for dd in defs:
        for u in dd["used_by"]:
            defines[u["policy"]].append(dd["id"])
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
    model = old.model if old is not None else None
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
    if model is not None:   # load the new search now, reusing the model, so the next question is quick
        from search import Searcher
        _SEARCHER = Searcher(LIB_IDX, LIB_POL, model=model)
    return meta


def _log(entry: dict) -> None:
    LIB.mkdir(parents=True, exist_ok=True)
    with gu.LOCK, open(CHANGES, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def apply(token: str, note: str, progress) -> dict:
    """Add or replace the previewed policy."""
    d = STAGE / token
    s = gu._read(d / "split.json", None) if re.fullmatch(r"[0-9a-f]{12}", token or "") else None
    if not s:
        raise ValueError("That upload is no longer waiting. Upload the PDF again.")
    pol, chunks = s["policy"], s["chunks"]
    pid = pol["policy"]
    cur = policies().get(pid)
    old = chunks_by_policy().get(pid, [])
    evidence = [c for c in chunks if c["kind"] != "definition"]
    diff = _diff(old, evidence) if cur else None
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


def discard(token: str) -> None:
    if re.fullmatch(r"[0-9a-f]{12}", token or ""):
        shutil.rmtree(STAGE / token, ignore_errors=True)
