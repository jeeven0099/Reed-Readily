"""Move Readily's file storage into the main database, once, into an empty schema.

Reads what the app has kept as files (the private dataset holds the live copy):

    <app>/library/policies/   policies.jsonl, chunks.jsonl, definitions.jsonl,  -> policies, policy_clauses,
                              split_report.json, tables.json                       policy_glossary
    <app>/library/index/      the vectors built for them (checked against the files)
    <pdfs>/<folder>/<file>    the policy PDFs, for each version's file hash
    <apl>/*.json              each APL as apl.py parsed it (its PDF beside it)  -> documents, document_passages
    <app>/questionnaires/*/   questions, parts, APL passages, Reed's answers    -> questionnaires,
                                                                                   questionnaire_questions
    <app>/guides/*/           the rules, the guide's sentences, Reed's checks   -> guides, guide_rules
    <docs>/<source>           the guide PDF, for its file hash
    <app>/journal.jsonl       every decision and edit                            -> journal
    <llm>/ledger.jsonl        every paid model call                              -> llm_calls
    <llm>/responses/*.json    the answers those calls returned                   -> llm_responses

Everything goes in one transaction: a failure leaves the database as it was. Each part runs once:
the policy library into an empty schema, the rest into one that holds no documents yet. Times in the
files carry no zone; --tz says which zone they were written in (the app's server runs in UTC).

    python readily/db_import.py --dsn "host=127.0.0.1 port=54329 user=bench dbname=readily_local" \
        --app data/app --apl data/apl --pdfs "../Public Policies" --docs ..

--only policies imports the policy library alone (migrating only to 0001); --only rest imports
everything else into a database whose library is already in.
"""
from __future__ import annotations

import argparse, hashlib, json, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import answers_db  # noqa: E402
import db  # noqa: E402
import library_db as L  # noqa: E402
from build_index import MODEL, policy_summary, read_jsonl, sha  # noqa: E402
from split_policies import defines_of, expand_definitions, merge_definitions, text_sha  # noqa: E402

IMPORTER = "import"           # created_by of rows made from files
REVIEWER = "alex"             # the analyst whose decisions the files hold
QUESTIONNAIRE_ISSUER = "DHCS"
DEFAULT_VERDICT_MODEL = "sonnet-5-5"   # answers saved before the model was written into each answer (the ledger
                                       # shows every questionnaire verdict call before then was sonnet-5-5)


class ImportError_(RuntimeError):
    pass


def _read(p: Path, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


class Clock:
    """Naive 'YYYY-MM-DD HH:MM[:SS]' times from the files, in the zone they were written in."""
    def __init__(self, tz: str):
        self.tz = ZoneInfo(tz)

    def __call__(self, s: str | None) -> datetime | None:
        if not s:
            return None
        s = s.replace("T", " ")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                return datetime.strptime(s, fmt).replace(tzinfo=self.tz)
            except ValueError:
                pass
        raise ImportError_(f"unreadable time {s!r}")


# ---------------------------------------------------------------- library
BASE_TABLES = Path(__file__).resolve().parent.parent / "data" / "policies" / "tables.json"


def import_library(conn, lib: Path, pdfs: Path | None, log) -> dict:
    pol_dir, idx = lib / "policies", lib / "index"
    meta = json.loads((idx / "meta.json").read_text())
    if meta["model"] != MODEL:
        raise ImportError_(f"the index was built with {meta['model']}, not {MODEL}")
    for name, h in meta["inputs"].items():
        if sha(pol_dir / name) != h:
            raise ImportError_(f"the index is stale: {name} changed after it was built")
    if (meta.get("definitions_in_search") or {}).get("on"):
        raise ImportError_("this index embedded definitions into the clause text; import expects context_text alone")
    policies = read_jsonl(pol_dir / "policies.jsonl")
    chunks = read_jsonl(pol_dir / "chunks.jsonl")
    defs = read_jsonl(pol_dir / "definitions.jsonl")
    chunk_ids = json.loads((idx / "chunk_ids.json").read_text())
    if chunk_ids != [c["id"] for c in chunks]:
        raise ImportError_("the index's clauses are not the library's clauses")
    policies, defs = _glossary(policies, defs, log)
    terms = _glossary_pieces(defs)
    reports = _read(pol_dir / "split_report.json", {})
    tables = _tables(pol_dir, chunks)
    chunk_emb = np.load(idx / "chunk_emb.npy")
    pol_row = {p: i for i, p in enumerate(json.loads((idx / "policy_ids.json").read_text()))}
    pol_emb = np.load(idx / "policy_emb.npy")
    by_pol: dict[str, list[int]] = {}
    for i, c in enumerate(chunks):
        by_pol.setdefault(c["policy"], []).append(i)
    n_files = 0
    for p in policies:
        code = p["policy"]
        rows = by_pol.get(code, [])
        summary = (policy_summary(p), pol_emb[pol_row[code]]) if code in pol_row else None
        pdf = pdfs / p.get("folder", "") / p["file"] if pdfs and p.get("file") else None
        fsha = hashlib.sha256(pdf.read_bytes()).hexdigest() if pdf and pdf.is_file() else None
        n_files += fsha is not None
        L.add_policy(conn, p, [chunks[i] for i in rows] + terms.get(code, []), model=MODEL, summary=summary,
                     clause_vecs=chunk_emb[rows] if rows else np.zeros((0, chunk_emb.shape[1])),
                     added_by=IMPORTER, file_sha256=fsha, tables=tables.get(code),
                     split_report=reports.get(code))
    n_terms = sum(map(len, terms.values()))
    log(f"library: {len(policies)} policies ({n_files} with their PDF's hash), {len(chunks)} clauses, "
        f"{n_terms} glossary entries ({len(defs)} distinct wordings), {sum(map(len, tables.values()))} tables")
    return {"policies": len(policies), "clauses": len(chunks), "glossary": n_terms, "definitions": len(defs),
            "pdf_hashes": n_files}


def _glossary_pieces(defs: list[dict]) -> dict[str, list[dict]]:
    """Each policy's own glossary entries, rebuilt from the merged glossary (the files keep only
    that): in page order, then the glossary's order. Only whitespace, case and a final full stop
    can differ from the policy's own wording, as merging ignored them."""
    out: dict[str, list[tuple]] = {}
    for n, piece in enumerate(expand_definitions(defs)):
        out.setdefault(piece["policy"], []).append((piece["page_start"], n, piece))
    return {code: [x[2] for x in sorted(v, key=lambda x: x[:2])] for code, v in out.items()}


def _tables(pol_dir: Path, chunks: list[dict]) -> dict[str, list[dict]]:
    """Table grids by policy, as the app shows them: the library's own tables.json, or for a
    library made before grids were kept, the built one, a grid only while its pieces' text still
    matches (policies_app._tables_of)."""
    f = pol_dir / "tables.json"
    have = {c["id"]: text_sha(c["text"]) for c in chunks}
    out = {}
    for code, ts in _read(f if f.exists() else BASE_TABLES, {}).items():
        keep = [t for t in ts if t["pieces"] and all(have.get(x["id"]) == x["sha"] for x in t["pieces"])]
        if keep:
            out[code] = keep
    return out


def _glossary(policies: list[dict], defs: list[dict], log) -> tuple[list[dict], list[dict]]:
    """The glossary rebuilt from its pieces, as the app rebuilds it when a policy changes. Libraries
    built before definition ids were numbered per slug gave terms differing only in punctuation one
    id between them; the rebuild must change nothing but those ids, and each policy's "defines"."""
    _, fixed = merge_definitions(expand_definitions(defs))
    def entries(ds):   # the glossary without its ids, whatever order its wordings came in
        return sorted(json.dumps({k: v for k, v in d.items() if k != "id"}, sort_keys=True, ensure_ascii=False)
                      for d in ds)
    if entries(fixed) != entries(defs):
        raise ImportError_("the glossary does not rebuild from its own pieces: it was not made by merge_definitions")
    before = defines_of(defs)
    if any(p.get("defines", []) != before.get(p["policy"], []) for p in policies):
        raise ImportError_("a policy's defines list does not match the glossary")
    after = defines_of(fixed)
    old_id = {json.dumps([d["term"], d["definition"]]): d["id"] for d in defs}
    renamed = sum(old_id[json.dumps([d["term"], d["definition"]])] != d["id"] for d in fixed)
    if renamed:
        log(f"glossary: {renamed} definition ids renumbered so each wording has an id of its own")
    return [{**p, "defines": after.get(p["policy"], [])} for p in policies], fixed


# ---------------------------------------------------------------- shared
def _file_sha(path: Path | None) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path and path.is_file() else None


def _span(pages: list[int]) -> tuple[int, int]:
    return min(pages), max(pages)


def _norm(s: str) -> str:
    return " ".join((s or "").replace("…", " ").split())


class Pieces:
    """Current clause rows by piece id, and the clauses a whole part is made of."""
    def __init__(self, conn):
        self.ids = L.current_clause_ids(conn)
        self.labels: dict[str, list[tuple[str, int]]] = {}
        for code, label, cid in conn.execute(
                """SELECT p.code, c.label, c.id FROM policy_clauses c JOIN policies p ON p.id = c.policy_id
                   WHERE p.status = 'current' ORDER BY p.code COLLATE "C", c.ord""").fetchall():
            self.labels.setdefault(code, []).append((label, cid))
        self.terms = {(code, term.casefold()): gid for code, term, gid in conn.execute(
            """SELECT p.code, g.term, g.id FROM policy_glossary g JOIN policies p ON p.id = g.policy_id
               WHERE p.status = 'current'""").fetchall()}

    def members(self, part_id: str) -> list[int]:
        """search.Searcher._members: the unit's own clause and everything under it."""
        code, _, unit = part_id.partition(":")
        return [cid for label, cid in self.labels.get(code, [])
                if label == unit or label.startswith((unit + ".", unit + "#"))]

    def cited(self, citations: list[dict]) -> tuple[list[str], list[int], list[int], list[str]]:
        """Reed's citations as numbers (GG.1503 III.A.2, GG.1503 definition: Terminally Ill), the exact
        clause rows and glossary rows they name, and the ones the library no longer has."""
        used, ids, gids, missing = [], [], [], []
        for c in citations or []:
            ref = c.get("clause_id") or c.get("part_id")
            code, _, rest = ref.partition(":")
            if rest.startswith("def:"):
                term = rest[4:]
                gid = self.terms.get((code, term.casefold()))
                if gid is None:
                    missing.append(ref)
                    continue
                num = f"{code} definition: {term}"
                gids += [gid] if gid not in gids else []
            else:
                got = [self.ids[ref]] if ref in self.ids else self.members(ref)
                if not got:
                    missing.append(ref)
                    continue
                num = f"{code} {rest}"
                ids += [i for i in got if i not in ids]
            if num not in used:
                used.append(num)
        return used, ids, gids, missing


# ---------------------------------------------------------------- APLs and other documents
APL_KINDS = {"para": "paragraph", "item": "item", "heading": "heading"}


def import_apl(conn, path: Path, pdfs: Path | None, clock: Clock, log) -> tuple[int, list[tuple[int, dict]]]:
    """One APL as parsed by apl.py: a documents row and its passages. Returns the row id and each
    passage's id with its block."""
    a = _read(path, None)
    if not a:
        raise ImportError_(f"{path}: not an APL")
    pdf = next((f for f in (path.with_suffix(".pdf"), pdfs and pdfs / a["id"] / path.with_suffix(".pdf").name)
                if f and f.is_file()), None)
    try:
        issued = datetime.strptime(a["date"], "%B %d, %Y").date() if a.get("date") else None
    except ValueError:
        raise ImportError_(f"{a['id']}: unreadable date {a['date']!r}") from None
    doc = conn.execute(
        """INSERT INTO documents (kind, code, version, status, title, issuer, issued, pages, footnotes, file_name,
                                  file_sha256, added_by)
           VALUES ('APL', %s, 1, 'current', %s, 'DHCS', %s, %s, %s, %s, %s, %s) RETURNING id""",
        [a["id"], a["title"], issued, a.get("pages"), json.dumps(a.get("footnotes") or {}, ensure_ascii=False),
         pdf.name if pdf else None, _file_sha(pdf), IMPORTER]).fetchone()[0]
    out = []
    for n, b in enumerate(a["blocks"], 1):
        if b["kind"] not in APL_KINDS:
            raise ImportError_(f"{a['id']}: unknown block kind {b['kind']!r}")
        p0, p1 = _span(b["pages"])
        pid = conn.execute(
            """INSERT INTO document_passages (document_id, ord, kind, heading, text, page_start, page_end)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            [doc, n, APL_KINDS[b["kind"]], b.get("heading") or "", b["text"], p0, p1]).fetchone()[0]
        out.append((pid, b))
    log(f"document {a['id']}: {len(out)} passages, {'with' if pdf else 'without'} its PDF's hash")
    return doc, out


def _passage_ids(p: dict | None, passages: list[tuple[int, dict]]) -> list[int]:
    """The APL passages a question's matched passage (apl.passage_for) is made of: the paragraphs on
    its pages that hold its words (it may be cut to the copied sentences), then the list it
    introduces, item by item in order after them (a list may run onto the next page; some passages
    are a list alone)."""
    if not p or not p.get("found"):
        return []
    pages = set(p.get("pages") or [])
    said = _norm(p.get("passage"))
    hit = lambda t, s: bool(t and s) and (t[:80] in s or s[:80] in t)  # noqa: E731
    at = [i for i, (_, b) in enumerate(passages)
          if b["kind"] != "heading" and pages & set(b["pages"]) and hit(_norm(b["text"]), said)]
    if said and not at:
        return []
    # a list with no lead paragraph is searched for from the first passage on its pages
    start = at[-1] if at else next((k for k, (_, b) in enumerate(passages) if pages & set(b["pages"])), 0) - 1
    out, i = [passages[k][0] for k in at], start
    for item in p.get("list") or []:
        s = _norm(item)
        i = next((k for k in range(i + 1, len(passages))
                  if passages[k][1]["kind"] != "heading" and hit(_norm(passages[k][1]["text"]), s)), None)
        if i is None:
            raise ImportError_(f"list item {item[:60]!r} is not in the APL after its passage")
        out.append(passages[i][0])
    return out


# ---------------------------------------------------------------- questionnaires
def import_questionnaire(conn, d: Path, clock: Clock, pieces: Pieces, apls: dict, log) -> dict:
    m = _read(d / "meta.json", None)
    if not m:
        raise ImportError_(f"{d}: no meta.json")
    qs = _read(d / "questions.json", [])
    parts = _read(d / "parts.json", {})
    passages = _read(d / "passages.json", {})
    answers = {a["n"]: a for a in _read(d / "answers.json", [])}
    # answers saved before answered_at was written: the time the answers file was last written
    answers_at = (datetime.fromtimestamp((d / "answers.json").stat().st_mtime, clock.tz)
                  if (d / "answers.json").exists() else None)
    apl = apls.get(m.get("apl"))
    if m.get("apl") and not apl:
        raise ImportError_(f"{m['id']}: its APL {m['apl']} was not imported (give --apl)")
    form = d / "form.pdf"
    qid = conn.execute(
        """INSERT INTO questionnaires (code, version, status, title, issuer, apl_id, plan_name, county, file_name,
                                       file_sha256, form_map, note, added_at, added_by)
           VALUES (%s, 1, 'current', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
        [m["id"], m["title"], QUESTIONNAIRE_ISSUER if m.get("apl") else None, apl and apl[0],
         m.get("plan_name"), m.get("county"), form.name if form.exists() else None, _file_sha(form),
         json.dumps(_read(d / "form_map.json", None), ensure_ascii=False), m.get("note") or "",
         clock(m.get("added")) or datetime.now(clock.tz), IMPORTER]).fetchone()[0]
    n_ans = n_linked = 0
    missing = []
    for q in qs:
        n = q["n"]
        pids = _passage_ids(passages.get(str(n)), apl[1]) if apl else []
        if passages.get(str(n), {}).get("found") and not pids:
            raise ImportError_(f"{m['id']} Q{n}: its APL passage matches no passage of {m['apl']}")
        n_linked += bool(pids)
        a = answers.get(n)
        row = {"reed_answer": None, "reed_verdict": None, "reed_explanation": None, "policies_used": [],
               "clause_ids": [], "glossary_ids": [], "answered_at": None, "model": None, "cost_usd": None}
        if a:
            if a["question"] != q["text"]:
                raise ImportError_(f"{m['id']} Q{n}: the answer was made for another wording of the question")
            used, ids, gids, miss = pieces.cited(a.get("citations"))
            missing += [f"{m['id']} Q{n}: {x}" for x in miss]
            row = {"reed_answer": a.get("answer"), "reed_verdict": a["verdict"],
                   "reed_explanation": a.get("explanation") or "", "policies_used": used, "clause_ids": ids,
                   "glossary_ids": gids,
                   "answered_at": clock(a.get("answered_at")) or answers_at,
                   "model": a.get("model") or DEFAULT_VERDICT_MODEL, "cost_usd": a.get("cost_usd")}
            n_ans += 1
        conn.execute(
            f"""INSERT INTO questionnaire_questions (questionnaire_id, n, text, reference, passage_ids, parts,
                                                     {', '.join(row)})
                VALUES (%s, %s, %s, %s, %s, %s, {', '.join(['%s'] * len(row))})""",
            [qid, n, q["text"], q.get("reference") or None, pids,
             json.dumps(parts[q["text"]], ensure_ascii=False) if q["text"] in parts else None, *row.values()])
    if missing:
        raise ImportError_("answers cite clauses the library does not have:\n  " + "\n  ".join(missing[:20]))
    extra = set(answers) - {q["n"] for q in qs}
    if extra:
        raise ImportError_(f"{m['id']}: answers for questions it does not have: {sorted(extra)}")
    _records(conn, "questionnaire", d, clock)
    log(f"questionnaire {m['id']}: {len(qs)} questions ({n_linked} linked to their APL passages), "
        f"{n_ans} answers")
    return {"id": qid, "questions": len(qs), "answers": n_ans, "linked": n_linked}


def _records(conn, kind: str, d: Path, clock: Clock) -> None:
    """The rest of what the tab keeps (answers_db): the APL passages, each answer's parts and what
    Reed read, Alex's reviews, a Guide's parts and rulings ... as the app itself saves them."""
    for name in answers_db.NAMES[kind]:
        data = _read(d / f"{name}.json", None)
        if data is not None:
            answers_db.save(conn, kind, d.name, name, data, REVIEWER, imported_from=clock.tz)


# ---------------------------------------------------------------- guides
GUIDE_STATUS = {"covered": "in_policy", "partial": "partly", "not_covered": "not_in_policy", "conflict": "conflict"}


def import_guide(conn, d: Path, pdfs: Path | None, clock: Clock, pieces: Pieces, log) -> dict:
    """A guide edition and its rules, each with the guide sentences it came from and Reed's check."""
    m = _read(d / "meta.json", None)
    if not m:
        raise ImportError_(f"{d}: no meta.json")
    rules = _read(d / "rules.json", [])
    checks = _read(d / "checks.json", {})
    parts = _read(d / "parts.json", {})
    st = _read(d / "structure.json", None)
    if not st:
        raise ImportError_(f"{m['id']}: no structure.json, so its rules cannot be quoted")
    # the guide's sentences, its table rows and its footnotes (fn73), each with the page it is on
    sent = {s["id"]: s for node in [*st["nodes"], *(st.get("footnotes") or {}).values()]
            for s in node.get("sentences") or []}
    pdf = (pdfs / st["source"]) if pdfs and st.get("source") else None
    marker = (m.get("chosen") or {}).get("marker")
    gid = conn.execute(
        """INSERT INTO guides (code, version, status, title, program, pages, marker, file_name, file_sha256, note,
                               added_at, added_by)
           VALUES (%s, 1, 'current', %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
        [m["id"], m["title"], m.get("program"), m.get("pages"), marker, st.get("source"), _file_sha(pdf),
         (m.get("chosen") or {}).get("note") or "", clock(m.get("added")) or datetime.now(clock.tz),
         IMPORTER]).fetchone()[0]
    n_chk = 0
    missing = []
    for n, r in enumerate(rules, 1):
        src = [sent[s] for s in r.get("sources") or [] if s in sent]
        if len(src) != len(r.get("sources") or []) or not src:
            raise ImportError_(f"{m['id']} {r['id']}: its guide sentences are not in structure.json")
        c = checks.get(r["id"])
        row = {"reed_status": None, "reed_explanation": None, "policies_used": [], "clause_ids": [],
               "glossary_ids": [], "checked_at": None, "model": None, "cost_usd": None}
        if c:
            used, ids, gids, miss = pieces.cited(c.get("citations"))
            missing += [f"{m['id']} {r['id']}: {x}" for x in miss]
            row = {"reed_status": GUIDE_STATUS[c["verdict"]], "reed_explanation": c.get("explanation") or "",
                   "policies_used": used, "clause_ids": ids, "glossary_ids": gids,
                   "checked_at": clock(c.get("checked_at")),
                   "model": c.get("model") or DEFAULT_VERDICT_MODEL, "cost_usd": c.get("cost_usd")}
            if row["checked_at"] is None:
                raise ImportError_(f"{m['id']} {r['id']}: its check has no time")
            n_chk += 1
        conn.execute(
            f"""INSERT INTO guide_rules (guide_id, key, ord, section, section_title, actor, strength, type, tier,
                                         obligation, question, elements, scope, dates, aliases, review_flags,
                                         source_ids, source_text, pages, {', '.join(row)})
                VALUES ({', '.join(['%s'] * (19 + len(row)))})""",
            [gid, r["id"], n, r["part"], (parts.get(r["part"]) or {}).get("title"), r.get("actor"),
             r.get("strength"), r.get("type"), r.get("tier"), r["obligation"], r.get("question"),
             r.get("elements") or [], r.get("scope"), json.dumps(r.get("dates") or [], ensure_ascii=False),
             r.get("aliases") or [], json.dumps(r.get("review_flags") or [], ensure_ascii=False),
             [s["id"] for s in src], " ".join(s["text"] for s in src), sorted({s["page"] for s in src}),
             *row.values()])
    if missing:
        raise ImportError_("checks cite clauses the library does not have:\n  " + "\n  ".join(missing[:20]))
    extra = set(checks) - {r["id"] for r in rules}
    if extra:
        raise ImportError_(f"{m['id']}: checks for rules it does not have: {sorted(extra)[:10]}")
    _records(conn, "guide", d, clock)
    log(f"guide {m['id']}: {len(rules)} rules, {n_chk} checked by Reed")
    return {"id": gid, "rules": len(rules), "checked": n_chk}


# ---------------------------------------------------------------- journal
def import_journal(conn, path: Path, clock: Clock, log) -> int:
    if not path.exists():
        log("journal: none")
        return 0
    qs = dict(conn.execute("SELECT code, id FROM questionnaires WHERE status = 'current'").fetchall())
    gs = dict(conn.execute("SELECT code, id FROM guides WHERE status = 'current'").fetchall())
    pols = dict(conn.execute("SELECT code, id FROM policies WHERE status = 'current'").fetchall())
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        tab = e.get("tab")
        rows.append((clock(e.get("t")), REVIEWER, tab,
                     qs.get(e.get("questionnaire")) if tab == "questionnaire" else None,
                     gs.get(e.get("guide")) if tab == "guide" else None,
                     pols.get(e.get("item")) if tab == "policies" else None, e.get("item"), e.get("action") or "",
                     json.dumps({k: v for k, v in e.items() if k not in ("t", "tab", "item", "action")},
                                ensure_ascii=False)))
    with conn.cursor() as cur, cur.copy("""COPY journal (at, by, tab, questionnaire_id, guide_id, policy_id, item,
                                                         action, detail) FROM STDIN""") as cp:
        for r in rows:
            cp.write_row(r)
    log(f"journal: {len(rows)} entries")
    return len(rows)


# ---------------------------------------------------------------- spend
def import_llm(conn, llm: Path, clock: Clock, log) -> dict:
    """The saved model answers and the spend ledger (0003)."""
    n_resp = 0
    with conn.cursor() as cur:
        for f in sorted((llm / "responses").glob("*.json")):
            step, _, key = f.stem.rpartition(".")   # {step}.{key}.json, as llm.py names them
            r = json.loads(f.read_text(encoding="utf-8"))
            cur.execute("""INSERT INTO llm_responses (step, cache_key, model, response, created_at)
                           VALUES (%s, %s, %s, %s, %s)""",
                        [step, key, r.get("model") or "", json.dumps(r, ensure_ascii=False),
                         datetime.fromtimestamp(f.stat().st_mtime, clock.tz)])
            n_resp += cur.rowcount
    n_calls, cost = 0, 0.0
    led = llm / "ledger.jsonl"
    if led.exists():
        with conn.cursor() as cur, cur.copy(
                """COPY llm_calls (at, step, model, effort, input_tokens, output_tokens, cache_creation_input_tokens,
                                   cache_read_input_tokens, cost_usd) FROM STDIN""") as cp:
            for line in led.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                e = json.loads(line)
                cp.write_row((clock(e["t"]), e["step"], e["model"], e.get("effort"), e.get("input_tokens") or 0,
                              e.get("output_tokens") or 0, e.get("cache_creation_input_tokens") or 0,
                              e.get("cache_read_input_tokens") or 0, e.get("cost_usd") or 0))
                n_calls += 1
                cost += e.get("cost_usd") or 0
    log(f"spend: {n_calls} calls in the ledger (${cost:.2f}), {n_resp} saved answers")
    return {"responses": n_resp, "calls": n_calls, "cost_usd": round(cost, 5)}


# ---------------------------------------------------------------- runs
def run_rest(conn, app: Path, apl: Path | None, tz: str = "UTC", log=print, pdfs: Path | None = None,
             llm: Path | None = None) -> dict:
    """Everything but the policy library, into a database that already holds it, in the caller's
    transaction: APLs, questionnaires, guides, the journal and the spend record."""
    if not conn.execute("SELECT count(*) FROM policies WHERE status = 'current'").fetchone()[0]:
        raise ImportError_("the policy library is empty: import it first (--only policies)")
    if conn.execute("""SELECT (SELECT count(*) FROM documents) + (SELECT count(*) FROM questionnaires)
                              + (SELECT count(*) FROM guides) + (SELECT count(*) FROM llm_calls)""").fetchone()[0]:
        raise ImportError_("the database already holds documents: the import runs once")
    clock = Clock(tz)
    apls = {}
    for f in sorted(apl.glob("*.json")) if apl else []:
        if f.name.endswith(".passages.json"):
            continue
        doc, passages = import_apl(conn, f, pdfs, clock, log)
        apls[_read(f, {})["id"]] = (doc, passages)
    pieces = Pieces(conn)
    out = {"documents": len(apls)}
    out["questionnaires"] = {d.name: import_questionnaire(conn, d, clock, pieces, apls, log)
                             for d in sorted((app / "questionnaires").glob("*")) if (d / "meta.json").exists()}
    out["guides"] = {d.name: import_guide(conn, d, pdfs, clock, pieces, log)
                     for d in sorted((app / "guides").glob("*")) if (d / "meta.json").exists()}
    out["journal"] = import_journal(conn, app / "journal.jsonl", clock, log)
    if llm:
        out["llm"] = import_llm(conn, llm, clock, log)
    return out


def run_policies(conn, app: Path, pdfs: Path | None, log=print) -> dict:
    """The policy library alone, in the caller's transaction."""
    if conn.execute("SELECT count(*) FROM policies").fetchone()[0]:
        raise ImportError_("the database already holds policies: the import runs once, into an empty schema")
    return {"library": import_library(conn, app / "library", pdfs, log)}


def run(conn, app: Path, apl: Path | None, tz: str = "UTC", log=print, pdfs: Path | None = None,
        docs: Path | None = None, llm: Path | None = None) -> dict:
    """The whole import, in the caller's transaction."""
    return {**run_policies(conn, app, pdfs, log), **run_rest(conn, app, apl, tz, log, docs, llm)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dsn", help="the main database (default: $DATABASE_URL)")
    ap.add_argument("--app", type=Path, default=Path("data/app"))
    ap.add_argument("--apl", type=Path, default=Path("data/apl"), help="the parsed APLs")
    ap.add_argument("--llm", type=Path, default=Path("data/llm"), help="the spend ledger and saved answers")
    ap.add_argument("--tz", default="UTC", help="zone the files' times were written in")
    ap.add_argument("--pdfs", type=Path, help="the policy PDFs, by folder, to record each one's hash")
    ap.add_argument("--docs", type=Path, help="the folder holding the guide PDFs, to record their hash")
    ap.add_argument("--only", choices=["policies", "rest"], help="the policy library alone, or all but it")
    a = ap.parse_args()
    store = db.STORES["main"]
    t0 = time.time()
    apl = a.apl if a.apl.exists() else None
    llm = a.llm if a.llm.exists() else None
    with db.connect(db.dsn_of(store, a.dsn)) as conn:
        db.migrate(conn, store.folder, store.schema, 1 if a.only == "policies" else None)
        conn.execute(f"SET search_path TO {store.schema}, public")
        with conn.transaction():
            if a.only == "policies":
                run_policies(conn, a.app, a.pdfs)
            elif a.only == "rest":
                run_rest(conn, a.app, apl, a.tz, pdfs=a.docs, llm=llm)
            else:
                run(conn, a.app, apl, a.tz, pdfs=a.pdfs, docs=a.docs, llm=llm)
    print(f"imported in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
