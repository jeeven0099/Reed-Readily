"""The Questionnaire and Guide-update tabs' records in the main database (0002, 0005).

The two tabs keep each questionnaire and each Guide as a few records:

    questionnaire   meta, questions, parts, passages (the APL text of each question), answers (Reed's),
                    review (Alex's), form_map
    guide           meta, structure, parts, rulings, rules, checks (Reed's), decisions (Alex's)

On files each record is a JSON file in the document's folder. On Postgres each is rows and columns:
a question or rule is one row holding its text, Reed's verdict, explanation, the policies he looked
in, rounds, words read and cost, and Alex's verdict, citations and note; each part of it is a row of
answer_parts (met, not met or conflict, the clause, the quote, Reed's note) and each clause or
definition Reed was shown is a row of answer_reads. This module reads and writes them in the shapes
the tabs use, so the tabs' code is the same either way:

    load(conn, kind, code, name, default)       the record, or default when the document has none
    save(conn, kind, code, name, data, by)      writes only what changed, in one transaction

A change to Reed's answer or Alex's review is written to the journal by the database itself
(journal_answer); `acting` names the change and adds what the Journal tab shows with it.
"""
from __future__ import annotations

import contextlib, json, threading
from datetime import datetime
from decimal import Decimal

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

KINDS = ("questionnaire", "guide")
REED = "reed"                    # who the database journal names for Reed's answers and checks
GUIDE_STATUS = {"covered": "in_policy", "partial": "partly", "not_covered": "not_in_policy", "conflict": "conflict"}
STATUS_GUIDE = {v: k for k, v in GUIDE_STATUS.items()}
NAMES = {"questionnaire": ("meta", "questions", "parts", "passages", "answers", "review", "form_map"),
         "guide": ("meta", "structure", "parts", "rulings", "rules", "checks", "decisions")}

_ACTING = threading.local()
_ZONE = threading.local()        # the zone the files' times were written in (db_import); none: this machine's


@contextlib.contextmanager
def acting(by: str, action: str, detail: dict):
    """Alex's decision being saved: its journal entry is the database's own (the row as it was),
    named `action` and holding `detail` (the question, the verdicts, her note) too."""
    _ACTING.now = (by, action, detail)
    try:
        yield
    finally:
        _ACTING.now = None


# ---------------------------------------------------------------- small helpers
def _t(at, seconds: bool = True) -> str | None:
    """A database time as the files write it: this machine's clock."""
    return at.astimezone().strftime("%Y-%m-%d %H:%M:%S" if seconds else "%Y-%m-%d %H:%M") if at else None


def _at(s: str | None) -> datetime | None:
    """A file time (this machine's clock, no zone) as a database time."""
    if not s:
        return None
    tz = getattr(_ZONE, "tz", None)
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            t = datetime.strptime(s.replace("T", " "), fmt)
            return t.replace(tzinfo=tz) if tz else t.astimezone()
        except ValueError:
            pass
    raise ValueError(f"unreadable time {s!r}")


def _num(x):
    return float(x) if isinstance(x, Decimal) else x


def _rows(conn, sql: str, args=()) -> list[dict]:
    with conn.cursor(row_factory=dict_row) as cur:
        return cur.execute(sql, args).fetchall()


GUIDE_COLS = ("id, code, title, program, pages, marker, note, added_at, state, error, sentences, markers, selection, "
              "chosen_mode, chosen_sections")          # all but the parsed Guide, which is large


def _doc(conn, kind: str, code: str) -> dict | None:
    sql = ("SELECT * FROM questionnaires" if kind == "questionnaire" else f"SELECT {GUIDE_COLS} FROM guides")
    got = _rows(conn, sql + " WHERE code = %s AND status = 'current'", [code])
    return got[0] if got else None


def exists(conn, kind: str, code: str) -> bool:
    table = {"questionnaire": "questionnaires", "guide": "guides"}[kind]
    return conn.execute(f"SELECT 1 FROM {table} WHERE code = %s AND status = 'current'", [code]).fetchone() is not None


def codes(conn, kind: str) -> list[str]:
    table = {"questionnaire": "questionnaires", "guide": "guides"}[kind]
    return [r[0] for r in conn.execute(f"SELECT code FROM {table} WHERE status = 'current' ORDER BY code").fetchall()]


# ---------------------------------------------------------------- citations as rows
def resolve(conn, refs) -> dict[str, tuple[list[int], list[int]]]:
    """Clause and definition ids (GG.1503:III.A.2, GG.1503:def:Hospice Care) -> the current rows they
    name: (clause rows, glossary rows). A part's id names its own clause and every sub-item under it
    (db_import.Pieces). Ids the library does not have are left out."""
    refs = sorted({r for r in refs if r})
    defs = [r for r in refs if ":def:" in r]
    clauses = [r for r in refs if ":def:" not in r]
    out: dict[str, tuple[list[int], list[int]]] = {}
    for ref, cid in conn.execute(
            """SELECT c.piece_id, c.id FROM policy_clauses c JOIN policies p ON p.id = c.policy_id
               WHERE p.status = 'current' AND c.piece_id = ANY(%s)""", [clauses]).fetchall():
        out[ref] = ([cid], [])
    rest = [r for r in clauses if r not in out]
    if rest:
        for ref, ids in conn.execute(
                """SELECT r.ref, array_agg(c.id ORDER BY c.ord)
                     FROM unnest(%s::text[]) r(ref)
                     JOIN policies p ON p.status = 'current' AND p.code = split_part(r.ref, ':', 1)
                     JOIN policy_clauses c ON c.policy_id = p.id
                      AND (c.label = substr(r.ref, strpos(r.ref, ':') + 1)
                           OR starts_with(c.label, substr(r.ref, strpos(r.ref, ':') + 1) || '.')
                           OR starts_with(c.label, substr(r.ref, strpos(r.ref, ':') + 1) || '#'))
                    GROUP BY r.ref""", [rest]).fetchall():
            out[ref] = (list(ids), [])
    if defs:
        for ref, ids in conn.execute(
                """SELECT r.ref, array_agg(g.id ORDER BY g.ord)
                     FROM unnest(%s::text[]) r(ref)
                     JOIN policies p ON p.status = 'current' AND p.code = split_part(r.ref, ':', 1)
                     JOIN policy_glossary g ON g.policy_id = p.id
                      AND lower(g.term) = lower(substr(r.ref, strpos(r.ref, ':def:') + 5))
                    GROUP BY r.ref""", [defs]).fetchall():
            out[ref] = ([], list(ids)[:1])
    return out


def cited(rows: dict, citations) -> tuple[list[str], list[int], list[int], list[str]]:
    """Citations as numbers (GG.1503 III.A.2, GG.1503 definition: Terminally Ill), the clause and
    glossary rows they name, and the ones the library does not have (db_import.Pieces.cited)."""
    used, ids, gids, missing = [], [], [], []
    for c in citations or []:
        ref = c.get("clause_id") or c.get("part_id")
        if not ref:
            continue
        code, _, rest = ref.partition(":")
        if ref not in rows:
            missing.append(ref)
            continue
        cids, g = rows[ref]
        num = f"{code} definition: {rest[4:]}" if rest.startswith("def:") else f"{code} {rest}"
        ids += [i for i in cids if i not in ids]
        gids += [i for i in g if i not in gids]
        if num not in used:
            used.append(num)
    return used, ids, gids, missing


# ---------------------------------------------------------------- Reed's answer: parts and reads
def _element(p: dict) -> dict:
    e = {"element": p["text"], "status": p["status"], "clause_id": p["cited"], "quote": p["quote"],
         "note": p["note"], "general": p["general"]}
    if p["role"] is not None:
        e["role"], e["of"] = p["role"], p["of_part"]
    if p["claimed_status"] is not None:
        e["claimed_status"] = p["claimed_status"]
    if p["cited_as"] is not None:
        e["cited_as"] = p["cited_as"]
    if p["quote_verified"] is not None:
        e["quote_verified"] = p["quote_verified"]
    if p["policy"] is not None:
        e["policy"], e["title"], e["pages"] = p["policy"], p["title"], p["pages"]
    if p["cited_part"] is not None:
        e["part_id"] = p["cited_part"]
    if p["extra"]:
        e["extra"] = True
    return e


def _reed(row: dict, parts: list[dict], reads: list[dict]) -> dict:
    """What verdict.Judge.run returned, rebuilt from the row and its parts and reads."""
    elements = [_element(p) for p in parts]
    clauses = [{"id": r["ref"], "how": r["how"], "via": r["via"], "found": r["found"], "heading": r["heading"],
                "pages": r["pages"], "text": r["text"]} for r in reads if r["kind"] == "clause"]
    return {
        "rounds": row["rounds"], "looked_in": row["policies_read"], "clauses_shown": [c["id"] for c in clauses],
        "clauses": clauses,
        "definitions": [{"id": r["ref"], "pages": r["pages"], "definition": r["text"], "source": r["source"]}
                        for r in reads if r["kind"] == "definition"],
        "words_read": row["words_read"], "cost_usd": _num(row["cost_usd"]),
        "explanation": row["reed_explanation"], "elements": elements, "element_problems": row["problems"],
        "general_only": row["general_only"],
        "citations": [{"clause_id": e["clause_id"], "part_id": e.get("part_id"), "policy": e.get("policy"),
                       "title": e.get("title"), "pages": e.get("pages"), "quote": e["quote"],
                       "general": e.get("general")}
                      for e in elements if e["status"] in ("met", "conflict")],
    }


def _children(conn, col: str, ids: list[int]) -> tuple[dict, dict]:
    parts: dict[int, list] = {}
    reads: dict[int, list] = {}
    for p in _rows(conn, f"SELECT * FROM answer_parts WHERE {col} = ANY(%s) ORDER BY {col}, ord", [ids]):
        parts.setdefault(p[col], []).append(p)
    for r in _rows(conn, f"SELECT * FROM answer_reads WHERE {col} = ANY(%s) ORDER BY {col}, kind, ord", [ids]):
        reads.setdefault(r[col], []).append(r)
    return parts, reads


def _save_children(conn, col: str, row_id: int, rec: dict, rows: dict) -> None:
    conn.execute(f"DELETE FROM answer_parts WHERE {col} = %s", [row_id])
    conn.execute(f"DELETE FROM answer_reads WHERE {col} = %s", [row_id])
    with conn.cursor() as cur:
        parts = []
        for k, e in enumerate(rec.get("elements") or [], 1):
            ids, gids = rows.get(e.get("clause_id") or "", ([], [])) if e["status"] in ("met", "conflict") \
                else ([], [])
            parts.append((row_id, k, e["element"], e.get("role"), e.get("of"), e["status"], e.get("claimed_status"),
                          e.get("clause_id") or "", e.get("part_id"), e.get("cited_as"), e.get("policy"),
                          e.get("title"), e.get("pages"), ids, gids, e.get("quote") or "", e.get("quote_verified"),
                          bool(e.get("general")), e.get("note") or "", bool(e.get("extra"))))
        if parts:
            cur.executemany(
                f"""INSERT INTO answer_parts ({col}, ord, text, role, of_part, status, claimed_status, cited,
                                              cited_part, cited_as, policy, title, pages, clause_ids, glossary_ids,
                                              quote, quote_verified, general, note, extra)
                    VALUES ({', '.join(['%s'] * 20)})""", parts)
        reads = []
        for k, c in enumerate(rec.get("clauses") or [], 1):
            ids, _ = rows.get(c["id"], ([], []))
            reads.append((row_id, "clause", k, c["id"], c.get("found") or [], c.get("how"), c.get("via"), None,
                          c.get("heading") or "", c.get("pages") or [], c.get("text") or "", ids, []))
        for k, d in enumerate(rec.get("definitions") or [], 1):
            _, gids = rows.get(d["id"], ([], []))
            reads.append((row_id, "definition", k, d["id"], [], None, None, d.get("source"), "",
                          d.get("pages") or [], d.get("definition") or "", [], gids))
        if reads:
            cur.executemany(
                f"""INSERT INTO answer_reads ({col}, kind, ord, ref, found, how, via, source, heading, pages, text,
                                              clause_ids, glossary_ids)
                    VALUES ({', '.join(['%s'] * 13)})""", reads)


def _refs_of(recs) -> set[str]:
    out = set()
    for r in recs:
        out |= {c.get("clause_id") or c.get("part_id") or "" for c in r.get("citations") or []}
        out |= {e.get("clause_id") or "" for e in r.get("elements") or []}
        out |= {c["id"] for c in r.get("clauses") or []} | {d["id"] for d in r.get("definitions") or []}
    return out


# ---------------------------------------------------------------- questionnaires
def _q_meta(d: dict) -> dict:
    m = {"id": d["code"], "title": d["title"], "apl": d["apl_code"], "added": _t(d["added_at"], False),
         "status": d["state"], "has_form": d["has_form"], "plan_name": d["plan_name"], "county": d["county"],
         "source_fmt": d["source_fmt"], "step_fmt": d["step_fmt"], "note": d["note"]}
    for k in ("apl_note", "form_note"):
        if d[k] is not None:
            m[k] = d[k]
    return m


def _passage(q: dict) -> dict:
    return {"reference": q["reference"] or "", "found": q["apl_found"], "weak_match": q["apl_weak"],
            "by_heading": q["apl_by_heading"], "heading": q["apl_heading"], "pages": q["apl_pages"],
            "passage": q["apl_text"], "list": q["apl_list"], "match": q["apl_match"]}


def _q_answers(conn, d: dict, ns: list[int] | None = None) -> list[dict]:
    qs = _rows(conn, """SELECT * FROM questionnaire_questions WHERE questionnaire_id = %s AND reed_verdict IS NOT NULL
                          AND (%s::int[] IS NULL OR n = ANY(%s::int[]))
                        ORDER BY n""", [d["id"], ns, ns])
    parts, reads = _children(conn, "question_id", [q["id"] for q in qs])
    out = []
    for q in qs:
        n = q["n"]
        psg = {**_passage(q), "document": d["apl_code"] or "APL"} if q["apl_found"] else None
        out.append({"n": n, "reference": q["reference"] or "", "question": q["text"], "parts": q["parts"],
                    "apl_passage": psg, "requirement": q["text"], "source": d["source_fmt"].format(n=n),
                    **_reed(q, parts.get(q["id"], []), reads.get(q["id"], [])),
                    "verdict": q["reed_verdict"], "model_verdict": q["reed_claimed"] or q["reed_verdict"],
                    "answer": q["reed_answer"], "answered_at": _t(q["answered_at"]), "model": q["model"]})
        out[-1] = {k: out[-1][k] for k in ANSWER_KEYS if k in out[-1]}
    return out


ANSWER_KEYS = ("n", "reference", "question", "parts", "apl_passage", "requirement", "source", "rounds", "looked_in",
               "clauses_shown", "clauses", "definitions", "words_read", "cost_usd", "verdict", "model_verdict",
               "answer", "explanation", "elements", "element_problems", "general_only", "citations", "answered_at",
               "model")


def _q_review(d: dict, qs: list[dict]) -> dict:
    return {str(q["n"]): {"action": q["alex_action"], "verdict": q["alex_verdict"], "answer": q["alex_answer"],
                          "model_verdict": q["reed_verdict_seen"], "citations": q["alex_cited"],
                          "note": q["alex_notes"], "t": _t(q["reviewed_at"], False)}
            for q in qs if q["alex_action"]}


def _load_questionnaire(conn, d: dict, name: str):
    if name == "meta":
        return _q_meta(d)
    if name == "form_map":
        return d["form_map"]
    if name == "answers":
        return _q_answers(conn, d)
    qs = _rows(conn, "SELECT * FROM questionnaire_questions WHERE questionnaire_id = %s ORDER BY n", [d["id"]])
    if name == "questions":
        return [{"n": q["n"], "text": q["text"], "reference": q["reference"] or ""} for q in qs]
    if name == "parts":
        return {q["text"]: q["parts"] for q in qs if q["parts"] is not None}
    if name == "passages":
        return {str(q["n"]): _passage(q) for q in qs if q["apl_found"] is not None}
    if name == "review":
        return _q_review(d, qs)
    raise KeyError(name)


def _save_questionnaire(conn, d: dict | None, code: str, name: str, data, by: str) -> None:
    if name == "meta":
        apl = data.get("apl")
        apl_id = conn.execute("""SELECT id FROM documents WHERE kind = 'APL' AND code = %s AND status = 'current'""",
                              [apl]).fetchone() if apl else None
        vals = {"title": data["title"], "apl_code": apl, "apl_id": apl_id and apl_id[0],
                "issuer": "DHCS" if apl else None, "state": data.get("status") or "ready",
                "has_form": bool(data.get("has_form")), "plan_name": data.get("plan_name"),
                "county": data.get("county"), "source_fmt": data.get("source_fmt") or "{n}",
                "step_fmt": data.get("step_fmt") or "{n}", "note": data.get("note") or "",
                "apl_note": data.get("apl_note"), "form_note": data.get("form_note")}
        if d is None:
            conn.execute(f"""INSERT INTO questionnaires (code, version, status, added_at, added_by, {', '.join(vals)})
                             VALUES (%s, 1, 'current', %s, %s, {', '.join(['%s'] * len(vals))})""",
                         [code, _at(data.get("added")) or datetime.now().astimezone(), by, *vals.values()])
        else:
            conn.execute(f"UPDATE questionnaires SET {', '.join(f'{k} = %s' for k in vals)} WHERE id = %s",
                         [*vals.values(), d["id"]])
        return
    if d is None:
        raise KeyError(code)
    if name == "form_map":
        conn.execute("UPDATE questionnaires SET form_map = %s WHERE id = %s", [Jsonb(data), d["id"]])
        return
    have = {q["n"]: q for q in _rows(conn, "SELECT * FROM questionnaire_questions WHERE questionnaire_id = %s",
                                     [d["id"]])}
    if name == "questions":
        keep = {q["n"] for q in data}
        for n in set(have) - keep:
            conn.execute("DELETE FROM questionnaire_questions WHERE id = %s", [have[n]["id"]])
        for q in data:
            ref = q.get("reference") or None
            if q["n"] not in have:
                conn.execute("""INSERT INTO questionnaire_questions (questionnaire_id, n, text, reference)
                                VALUES (%s, %s, %s, %s)""", [d["id"], q["n"], q["text"], ref])
            elif (have[q["n"]]["text"], have[q["n"]]["reference"]) != (q["text"], ref):
                conn.execute("UPDATE questionnaire_questions SET text = %s, reference = %s WHERE id = %s",
                             [q["text"], ref, have[q["n"]]["id"]])
        return
    if name == "parts":
        for q in have.values():
            want = data.get(q["text"])
            if want != q["parts"]:
                conn.execute("UPDATE questionnaire_questions SET parts = %s WHERE id = %s",
                             [Jsonb(want) if want is not None else None, q["id"]])
        return
    if name == "passages":
        for n, q in have.items():
            p = data.get(str(n))
            if p is None:
                vals = [None, None, None, None, [], None, [], None]
            else:
                vals = [bool(p.get("found")), bool(p.get("weak_match")), bool(p.get("by_heading")), p.get("heading"),
                        p.get("pages") or [], p.get("passage"), p.get("list") or [], p.get("match")]
            conn.execute("""UPDATE questionnaire_questions SET apl_found = %s, apl_weak = %s, apl_by_heading = %s,
                                   apl_heading = %s, apl_pages = %s, apl_text = %s, apl_list = %s, apl_match = %s
                             WHERE id = %s""", [*vals, q["id"]])
        return
    if name == "answers":
        todo = _todo(conn, d, data, lambda a: have.get(a["n"]), "answered_at",
                     lambda some: {a["n"]: a for a in _q_answers(conn, d, [x["n"] for x in some])})
        rows = resolve(conn, _refs_of(todo))
        for a in todo:
            q = have.get(a["n"])
            if q is None:
                raise KeyError(f"{code} Q{a['n']}")
            used, ids, gids, _ = cited(rows, a.get("citations"))
            conn.execute(
                """UPDATE questionnaire_questions
                      SET reed_answer = %s, reed_verdict = %s, reed_claimed = %s, reed_explanation = %s,
                          policies_used = %s, clause_ids = %s, glossary_ids = %s, answered_at = %s, model = %s,
                          cost_usd = %s, policies_read = %s, rounds = %s, words_read = %s, general_only = %s,
                          problems = %s, needs_recheck = false
                    WHERE id = %s""",
                [a.get("answer"), a["verdict"], a.get("model_verdict"), a.get("explanation") or "", used, ids, gids,
                 _at(a.get("answered_at")) or q["answered_at"] or datetime.now().astimezone(), a.get("model") or q["model"],
                 a.get("cost_usd"), a.get("looked_in") or [], a.get("rounds"), a.get("words_read"),
                 a.get("general_only") or [], a.get("element_problems") or [], q["id"]])
            _save_children(conn, "question_id", q["id"], a, rows)
        for n in {n for n, q in have.items() if q["reed_verdict"] is not None} - {a["n"] for a in data}:
            _clear_answer(conn, "questionnaire_questions", "question_id", have[n]["id"])
        return
    if name == "review":
        old = _q_review(d, list(have.values()))
        for n, q in have.items():
            want = data.get(str(n))
            if want == old.get(str(n)):
                continue
            if want is None:
                conn.execute("""UPDATE questionnaire_questions
                                   SET alex_action = NULL, alex_verdict = NULL, alex_answer = NULL,
                                       reed_verdict_seen = NULL, alex_cited = '{}', alex_clause_ids = '{}',
                                       alex_glossary_ids = '{}', alex_notes = '', reviewed_at = NULL,
                                       reviewed_by = NULL
                                 WHERE id = %s""", [q["id"]])
                continue
            rows = resolve(conn, want.get("citations") or [])
            _, ids, gids, _ = cited(rows, [{"clause_id": c} for c in want.get("citations") or []])
            conn.execute("""UPDATE questionnaire_questions
                               SET alex_action = %s, alex_verdict = %s, alex_answer = %s, reed_verdict_seen = %s,
                                   alex_cited = %s, alex_clause_ids = %s, alex_glossary_ids = %s, alex_notes = %s,
                                   reviewed_at = %s, reviewed_by = %s
                             WHERE id = %s""",
                         [want["action"], want["verdict"], want.get("answer"), want.get("model_verdict"),
                          want.get("citations") or [], ids, gids, want.get("note") or "",
                          _at(want.get("t")) or datetime.now().astimezone(), by, q["id"]])
        return
    raise KeyError(name)


def _differs(old: dict | None, new: dict) -> bool:
    """Whether a saved answer or check is new or changed (ignoring what the database does not keep)."""
    if old is None:
        return True
    skip = {"label", "cost_usd"} | {k for k in ("answered_at", "checked_at", "model") if not new.get(k)}
    return (_cost(old.get("cost_usd")) != _cost(new.get("cost_usd"))
            or any(old.get(k) != new.get(k) for k in set(old) | set(new) if k not in skip))


def _cost(x):
    return None if x is None else round(float(x), 5)       # as numeric(10, 5) keeps it


def _todo(conn, d: dict, recs: list[dict], row_of, stamp: str, load_some) -> list[dict]:
    """The answers or checks among recs that are new or changed. One that carries its time and
    has the same time, verdict, explanation, cost, rounds and words read as its row is the same
    answer (a row the import filled with the summary alone has no rounds yet); the others
    (the command-line answers carry no time) are compared in full."""
    todo, unsure = [], []
    for rec in recs:
        row = row_of(rec)
        if row is None:
            raise KeyError(f"{d['code']}: no {'question' if stamp == 'answered_at' else 'rule'} "
                           f"{rec.get('n', rec.get('id'))}")
        verdict = row["reed_verdict"] if stamp == "answered_at" else STATUS_GUIDE.get(row["reed_status"])
        if verdict is None:
            todo.append(rec)
        elif rec.get(stamp):
            if (_t(row[stamp]), verdict, row["reed_explanation"] or "", _cost(row["cost_usd"]), row["rounds"],
                    row["words_read"]) != (rec[stamp], rec["verdict"], rec.get("explanation") or "",
                                           _cost(rec.get("cost_usd")), rec.get("rounds"), rec.get("words_read")):
                todo.append(rec)
        else:
            unsure.append(rec)
    if unsure:
        old = load_some(unsure)
        todo += [rec for rec in unsure if _differs(old.get(rec.get("n", rec.get("id"))), rec)]
    return todo


def _clear_answer(conn, table: str, col: str, row_id: int) -> None:
    cols = ("reed_answer = NULL, reed_verdict = NULL, answered_at = NULL" if table == "questionnaire_questions"
            else "reed_status = NULL, checked_at = NULL, checked_hash = NULL, guide_source = NULL")
    conn.execute(f"""UPDATE {table} SET {cols}, reed_claimed = NULL, reed_explanation = NULL, policies_used = '{{}}',
                            clause_ids = '{{}}', glossary_ids = '{{}}', model = NULL, cost_usd = NULL,
                            policies_read = '{{}}', rounds = NULL, words_read = NULL, general_only = '{{}}',
                            problems = '{{}}', needs_recheck = false
                      WHERE id = %s""", [row_id])
    conn.execute(f"DELETE FROM answer_parts WHERE {col} = %s", [row_id])
    conn.execute(f"DELETE FROM answer_reads WHERE {col} = %s", [row_id])


# ---------------------------------------------------------------- guides
def _g_meta(d: dict) -> dict:
    m = {"id": d["code"], "title": d["title"], "program": d["program"] or "", "added": _t(d["added_at"], False),
         "status": d["state"], "markers": d["markers"], "pages": d["pages"], "sentences": d["sentences"],
         "selection": d["selection"], "chosen": None}
    if d["chosen_mode"]:
        c = {"mode": d["chosen_mode"], "marker": d["marker"]}
        if d["chosen_mode"] != "markers" or d["chosen_sections"]:
            c["sections"] = d["chosen_sections"]
        if d["note"]:
            c["note"] = d["note"]
        m["chosen"] = c
    if d["error"]:
        m["error"] = d["error"]
    return m


def _g_parts(conn, d: dict) -> dict:
    ps = _rows(conn, "SELECT * FROM guide_parts WHERE guide_id = %s ORDER BY id", [d["id"]])
    sents: dict[int, list] = {}
    for s in _rows(conn, """SELECT * FROM guide_part_sentences WHERE part_id = ANY(%s) ORDER BY part_id, ord""",
                   [[p["id"] for p in ps]]):
        sents.setdefault(s["part_id"], []).append(
            {"id": s["sid"], "page": s["page"], "kind": s["kind"], "heading": s["heading"], "text": s["text"],
             "links": s["links"]})
    return {p["key"]: {"key": p["key"], "id": p["part_id"], "title": p["title"], "pages": p["pages"],
                       "words": p["words"], "marker": p["marker"], "sentences": sents.get(p["id"], []), "sig": p["sig"]}
            for p in ps}


def _g_rule(r: dict) -> dict:
    out = {"id": r["key"], "part": r["section"], "origin": r["origin"], "actor": r["actor"], "strength": r["strength"],
           "type": r["type"], "obligation": r["obligation"], "question": r["question"], "elements": r["elements"],
           "scope": r["scope"], "dates": r["dates"], "aliases": r["aliases"], "sources": r["source_ids"],
           "tier": r["tier"], "review_flags": r["review_flags"]}
    if r["edited_at"]:
        out["edited"] = _t(r["edited_at"], False)
    return out


def _g_checks(conn, d: dict, keys: list[str] | None = None) -> dict:
    rs = _rows(conn, """SELECT * FROM guide_rules WHERE guide_id = %s AND reed_status IS NOT NULL
                          AND (%s::text[] IS NULL OR key = ANY(%s::text[])) ORDER BY ord""", [d["id"], keys, keys])
    parts, reads = _children(conn, "rule_id", [r["id"] for r in rs])
    out = {}
    for r in rs:
        verdict = STATUS_GUIDE[r["reed_status"]]
        out[r["key"]] = {
            "id": r["key"], "part": r["section"], "strength": r["strength"], "type": r["type"], "actor": r["actor"],
            "obligation": r["obligation"], "question": r["question"], "sources": r["source_ids"],
            "review_flags": r["review_flags"], "tier": r["tier"], "guide": r["guide_source"],
            "requirement": r["question"], "source": r["guide_source"],
            **_reed(r, parts.get(r["id"], []), reads.get(r["id"], [])),
            "verdict": verdict, "model_verdict": STATUS_GUIDE[r["reed_claimed"]] if r["reed_claimed"] else verdict,
            "answer": "Yes" if verdict == "covered" else "No", "rule_hash": r["checked_hash"], "model": r["model"],
            "checked_at": _t(r["checked_at"])}
        out[r["key"]] = {k: out[r["key"]][k] for k in CHECK_KEYS}
    return out


CHECK_KEYS = ("id", "part", "strength", "type", "actor", "obligation", "question", "sources", "review_flags", "tier",
              "guide", "requirement", "source", "rounds", "looked_in", "clauses_shown", "clauses", "definitions",
              "words_read", "cost_usd", "verdict", "model_verdict", "answer", "explanation", "elements",
              "element_problems", "general_only", "citations", "rule_hash", "model", "checked_at")


def _g_decisions(rs: list[dict]) -> dict:
    return {r["key"]: {"action": r["alex_action"], "verdict": STATUS_GUIDE[r["alex_status"]],
                       "model_verdict": STATUS_GUIDE.get(r["reed_status_seen"]), "note": r["alex_notes"],
                       "t": _t(r["reviewed_at"], False)}
            for r in rs if r["alex_action"]}


def _load_guide(conn, d: dict, name: str):
    if name == "meta":
        return _g_meta(d)
    if name == "structure":
        return conn.execute("SELECT structure FROM guides WHERE id = %s", [d["id"]]).fetchone()[0]
    if name == "parts":
        return _g_parts(conn, d)
    if name == "rulings":
        ps = _rows(conn, "SELECT id, key, unresolved FROM guide_parts WHERE guide_id = %s AND ruled ORDER BY id",
                   [d["id"]])
        by: dict[int, list] = {}
        for x in _rows(conn, "SELECT * FROM guide_rulings WHERE part_id = ANY(%s) ORDER BY part_id, ord",
                       [[p["id"] for p in ps]]):
            by.setdefault(x["part_id"], []).append({"id": x["sid"], "ruling": x["ruling"], "reason": x["reason"]})
        return {p["key"]: {"rulings": by.get(p["id"], []), "unresolved": p["unresolved"]} for p in ps}
    if name == "checks":
        return _g_checks(conn, d)
    rs = _rows(conn, "SELECT * FROM guide_rules WHERE guide_id = %s ORDER BY ord", [d["id"]])
    if name == "rules":
        return [_g_rule(r) for r in rs]
    if name == "decisions":
        return _g_decisions(rs)
    raise KeyError(name)


def _sentences(conn, d: dict, sids: set[str]) -> dict[str, dict]:
    """The Guide's sentences by id (guide_update.sentences_of): their text and page. From its
    parts, or from the parsed Guide for one no part holds."""
    out = {}
    for sid, page, text in conn.execute(
            """SELECT DISTINCT ON (s.sid) s.sid, s.page, s.text FROM guide_part_sentences s
                 JOIN guide_parts p ON p.id = s.part_id
                WHERE p.guide_id = %s AND s.sid = ANY(%s)""", [d["id"], sorted(sids)]).fetchall():
        out[sid] = {"id": sid, "page": page, "text": text}
    if sids - set(out):
        st = conn.execute("SELECT structure FROM guides WHERE id = %s", [d["id"]]).fetchone()[0] or {}
        for node in [*(st.get("nodes") or []), *((st.get("footnotes") or {}).values())]:
            for s in node.get("sentences") or []:
                if s["id"] in sids:
                    out.setdefault(s["id"], s)
    return out


def _save_guide(conn, d: dict | None, code: str, name: str, data, by: str) -> None:
    if name == "meta":
        c = data.get("chosen") or {}
        vals = {"title": data["title"], "program": data.get("program") or None, "pages": data.get("pages") or None,
                "state": data.get("status") or "ready", "error": data.get("error"),
                "markers": Jsonb(data.get("markers") or []), "sentences": data.get("sentences"),
                "selection": data.get("selection") or [], "chosen_mode": c.get("mode"),
                "marker": c.get("marker"), "chosen_sections": c.get("sections") or []}
        if c.get("note") is not None or d is None:
            vals["note"] = c.get("note") or ""
        if d is None:
            conn.execute(f"""INSERT INTO guides (code, version, status, added_at, added_by, {', '.join(vals)})
                             VALUES (%s, 1, 'current', %s, %s, {', '.join(['%s'] * len(vals))})""",
                         [code, _at(data.get("added")) or datetime.now().astimezone(), by, *vals.values()])
        else:
            conn.execute(f"UPDATE guides SET {', '.join(f'{k} = %s' for k in vals)} WHERE id = %s",
                         [*vals.values(), d["id"]])
        return
    if d is None:
        raise KeyError(code)
    if name == "structure":
        conn.execute("UPDATE guides SET structure = %s WHERE id = %s", [Jsonb(data), d["id"]])
        return
    if name == "parts":
        old = _g_parts(conn, d)
        for key, p in data.items():
            if old.get(key) == p:
                continue
            vals = [p["id"], p["title"], p.get("pages") or [], p.get("words") or 0, p.get("marker"), p["sig"]]
            pid = conn.execute(
                """INSERT INTO guide_parts (guide_id, key, part_id, title, pages, words, marker, sig)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (guide_id, key) DO UPDATE
                      SET part_id = EXCLUDED.part_id, title = EXCLUDED.title, pages = EXCLUDED.pages,
                          words = EXCLUDED.words, marker = EXCLUDED.marker, sig = EXCLUDED.sig
                   RETURNING id""", [d["id"], key, *vals]).fetchone()[0]
            conn.execute("DELETE FROM guide_part_sentences WHERE part_id = %s", [pid])
            with conn.cursor() as cur:
                cur.executemany(
                    """INSERT INTO guide_part_sentences (part_id, ord, sid, kind, heading, page, text, links)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                    [(pid, k, s["id"], s.get("kind"), s.get("heading") or "", s.get("page"), s["text"],
                      Jsonb(s.get("links") or [])) for k, s in enumerate(p.get("sentences") or [], 1)])
        for key in set(old) - set(data):
            conn.execute("DELETE FROM guide_parts WHERE guide_id = %s AND key = %s", [d["id"], key])
        return
    if name == "rulings":
        ps = dict(conn.execute("SELECT key, id FROM guide_parts WHERE guide_id = %s", [d["id"]]).fetchall())
        missing = set(data) - set(ps)
        if missing:
            raise KeyError(f"{code}: rulings for parts it does not have: {sorted(missing)}")
        old = _load_guide(conn, d, "rulings")
        for key, pid in ps.items():
            want = data.get(key)
            if want == old.get(key):
                continue
            conn.execute("DELETE FROM guide_rulings WHERE part_id = %s", [pid])
            conn.execute("UPDATE guide_parts SET ruled = %s, unresolved = %s WHERE id = %s",
                         [want is not None, Jsonb((want or {}).get("unresolved") or []), pid])
            with conn.cursor() as cur:
                cur.executemany("""INSERT INTO guide_rulings (part_id, ord, sid, ruling, reason)
                                   VALUES (%s, %s, %s, %s, %s)""",
                                [(pid, k, x["id"], x["ruling"], x.get("reason") or "")
                                 for k, x in enumerate((want or {}).get("rulings") or [], 1)])
        return
    have = {r["key"]: r for r in _rows(conn, "SELECT * FROM guide_rules WHERE guide_id = %s", [d["id"]])}
    if name == "rules":
        sent = _sentences(conn, d, {s for r in data for s in r.get("sources") or []})
        titles = dict(conn.execute("SELECT key, title FROM guide_parts WHERE guide_id = %s", [d["id"]]).fetchall())
        keep = {r["id"] for r in data}
        for key in set(have) - keep:
            conn.execute("DELETE FROM guide_rules WHERE id = %s", [have[key]["id"]])
        conn.execute("UPDATE guide_rules SET ord = -ord WHERE guide_id = %s AND ord > 0", [d["id"]])
        for k, r in enumerate(data, 1):
            src = [sent[s] for s in r.get("sources") or [] if s in sent]
            vals = {"ord": k, "section": r["part"], "section_title": titles.get(r["part"]), "origin": r.get("origin") or "",
                    "actor": r.get("actor"), "strength": r.get("strength"), "type": r.get("type"),
                    "tier": r.get("tier"), "obligation": r.get("obligation") or "", "question": r.get("question"),
                    "elements": r.get("elements") or [], "scope": r.get("scope"),
                    "dates": Jsonb(r.get("dates") or []), "aliases": r.get("aliases") or [],
                    "review_flags": Jsonb(r.get("review_flags") or []), "source_ids": r.get("sources") or [],
                    "source_text": " ".join(s["text"] for s in src),
                    "pages": sorted({s["page"] for s in src if s.get("page") is not None}),
                    "edited_at": _at(r.get("edited"))}
            if r["id"] not in have:
                conn.execute(f"""INSERT INTO guide_rules (guide_id, key, {', '.join(vals)})
                                 VALUES (%s, %s, {', '.join(['%s'] * len(vals))})""", [d["id"], r["id"], *vals.values()])
            else:
                conn.execute(f"UPDATE guide_rules SET {', '.join(f'{c} = %s' for c in vals)} WHERE id = %s",
                             [*vals.values(), have[r["id"]]["id"]])
        return
    if name == "checks":
        todo = _todo(conn, d, list(data.values()), lambda c: have.get(c["id"]), "checked_at",
                     lambda some: _g_checks(conn, d, [x["id"] for x in some]))
        rows = resolve(conn, _refs_of(todo))
        for c in todo:
            r = have.get(c["id"])
            if r is None:
                raise KeyError(f"{code} {c['id']}")
            used, ids, gids, _ = cited(rows, c.get("citations"))
            conn.execute(
                """UPDATE guide_rules
                      SET reed_status = %s, reed_claimed = %s, reed_explanation = %s, policies_used = %s,
                          clause_ids = %s, glossary_ids = %s, checked_at = %s, model = %s, cost_usd = %s,
                          policies_read = %s, rounds = %s, words_read = %s, general_only = %s, problems = %s,
                          checked_hash = %s, guide_source = %s, needs_recheck = false
                    WHERE id = %s""",
                [GUIDE_STATUS[c["verdict"]], GUIDE_STATUS.get(c.get("model_verdict")), c.get("explanation") or "",
                 used, ids, gids, _at(c.get("checked_at")) or r["checked_at"] or datetime.now().astimezone(),
                 c.get("model") or r["model"], c.get("cost_usd"), c.get("looked_in") or [], c.get("rounds"), c.get("words_read"),
                 c.get("general_only") or [], c.get("element_problems") or [], c.get("rule_hash"),
                 c.get("guide") or c.get("source"), r["id"]])
            _save_children(conn, "rule_id", r["id"], c, rows)
        for key in {k for k, r in have.items() if r["reed_status"] is not None} - set(data):
            _clear_answer(conn, "guide_rules", "rule_id", have[key]["id"])
        return
    if name == "decisions":
        old = _g_decisions(list(have.values()))
        for key, r in have.items():
            want = data.get(key)
            if want == old.get(key):
                continue
            if want is None:
                conn.execute("""UPDATE guide_rules SET alex_action = NULL, alex_status = NULL, reed_status_seen = NULL,
                                       alex_notes = '', reviewed_at = NULL, reviewed_by = NULL WHERE id = %s""",
                             [r["id"]])
                continue
            conn.execute("""UPDATE guide_rules SET alex_action = %s, alex_status = %s, reed_status_seen = %s,
                                   alex_notes = %s, reviewed_at = %s, reviewed_by = %s WHERE id = %s""",
                         [want["action"], GUIDE_STATUS[want["verdict"]], GUIDE_STATUS.get(want.get("model_verdict")),
                          want.get("note") or "", _at(want.get("t")) or datetime.now().astimezone(), by, r["id"]])
        return
    raise KeyError(name)


# ---------------------------------------------------------------- the two entry points
def load(conn, kind: str, code: str, name: str, default=None):
    if name not in NAMES[kind]:
        raise KeyError(name)
    d = _doc(conn, kind, code)
    if d is None:
        return default
    got = (_load_questionnaire if kind == "questionnaire" else _load_guide)(conn, d, name)
    return default if got is None else got


def save(conn, kind: str, code: str, name: str, data, by: str, *, imported_from=None) -> None:
    """Write a record. Reed's answers and checks are journaled as Reed's; anything else as `by`'s,
    named and described by `acting` when one is open. imported_from (db_import): the zone the
    files' times were written in; nothing is journaled, as the import brings the files' journal."""
    if name not in NAMES[kind]:
        raise KeyError(name)
    now = getattr(_ACTING, "now", None)
    _ZONE.tz = imported_from
    with conn.transaction():
        if imported_from is not None:
            conn.execute("SELECT set_config('readily.quiet', 'on', true)")
        if name in ("answers", "checks"):
            conn.execute("SELECT set_config('readily.by', %s, true)", [REED])
        else:
            conn.execute("SELECT set_config('readily.by', %s, true)", [now[0] if now else by])
            if now:
                conn.execute("SELECT set_config('readily.action', %s, true), set_config('readily.detail', %s, true)",
                             [now[1], json.dumps(now[2], ensure_ascii=False)])
        try:
            d = _doc(conn, kind, code)
            (_save_questionnaire if kind == "questionnaire" else _save_guide)(conn, d, code, name, data, by)
        finally:
            _ZONE.tz = None
        if imported_from is not None:
            conn.execute("SELECT set_config('readily.quiet', '', true)")


# ---------------------------------------------------------------- what used a policy
def uses(conn, code: str) -> dict:
    """Questionnaire answers and Guide checks that read or cited a policy (policies_app.uses):
    one of the clauses Reed was shown is in it, or a part he found met or in conflict cites it."""
    out = {}
    for kind, sql in (
            ("questionnaires", """SELECT d.code, d.title, x.n::text,
                                         EXISTS (SELECT 1 FROM answer_parts a WHERE a.question_id = x.id
                                                    AND a.status IN ('met', 'conflict') AND a.policy = %(c)s)
                                    FROM questionnaire_questions x JOIN questionnaires d ON d.id = x.questionnaire_id
                                   WHERE d.status = 'current' AND x.reed_verdict IS NOT NULL
                                     AND (EXISTS (SELECT 1 FROM answer_reads r WHERE r.question_id = x.id
                                                     AND r.kind = 'clause' AND split_part(r.ref, ':', 1) = %(c)s)
                                          OR EXISTS (SELECT 1 FROM answer_parts a WHERE a.question_id = x.id
                                                        AND a.status IN ('met', 'conflict') AND a.policy = %(c)s))
                                   ORDER BY d.code, x.n"""),
            ("guides", """SELECT d.code, d.title, x.key,
                                 EXISTS (SELECT 1 FROM answer_parts a WHERE a.rule_id = x.id
                                            AND a.status IN ('met', 'conflict') AND a.policy = %(c)s)
                            FROM guide_rules x JOIN guides d ON d.id = x.guide_id
                           WHERE d.status = 'current' AND x.reed_status IS NOT NULL
                             AND (EXISTS (SELECT 1 FROM answer_reads r WHERE r.rule_id = x.id
                                             AND r.kind = 'clause' AND split_part(r.ref, ':', 1) = %(c)s)
                                  OR EXISTS (SELECT 1 FROM answer_parts a WHERE a.rule_id = x.id
                                                AND a.status IN ('met', 'conflict') AND a.policy = %(c)s))
                           ORDER BY d.code, x.ord""")):
        docs: dict[str, dict] = {}
        for dcode, title, item, cited_ in conn.execute(sql, {"c": code}).fetchall():
            doc = docs.setdefault(dcode, {"id": dcode, "title": title, "items": []})
            doc["items"].append({"n": int(item), "cited": cited_} if kind == "questionnaires"
                                else {"id": item, "cited": cited_})
        out[kind] = list(docs.values())
    out["count"] = sum(len(x["items"]) for x in out["questionnaires"] + out["guides"])
    return out


# ---------------------------------------------------------------- the journal
def journal(conn, entry: dict, by: str) -> dict:
    """A file-shaped journal entry ({t, tab, item, action, questionnaire or guide, ...}) as a row."""
    tab = entry["tab"]
    q = g = None
    if tab == "questionnaire":
        d = _doc(conn, "questionnaire", entry.get("questionnaire"))
        q = d and d["id"]
    elif tab == "guide":
        d = _doc(conn, "guide", entry.get("guide"))
        g = d and d["id"]
    detail = {k: v for k, v in entry.items() if k not in ("t", "tab", "item", "action", "questionnaire", "guide")}
    conn.execute("""INSERT INTO journal (at, by, tab, questionnaire_id, guide_id, item, action, detail)
                    VALUES (coalesce(%s, now()), %s, %s, %s, %s, %s, %s, %s)""",
                 [_at(entry.get("t")), by, tab, q, g, entry.get("item"), entry["action"], Jsonb(detail)])
    return entry


def read_journal(conn, by: str) -> list[dict]:
    """`by`'s journal, oldest first, in the files' shape: what the Journal tab shows. Reed's answers and
    the citations the database moved to a policy's new version are not her decisions."""
    out = []
    for at, tab, item, action, detail, qcode, gcode in conn.execute(
            """SELECT j.at, j.tab, j.item, j.action, j.detail, q.code, g.code
                 FROM journal j LEFT JOIN questionnaires q ON q.id = j.questionnaire_id
                 LEFT JOIN guides g ON g.id = j.guide_id
                WHERE j.by = %s AND j.action NOT IN ('citations moved', 'answer changed')
                ORDER BY j.at, j.id""", [by]).fetchall():
        e = {"t": _t(at), "tab": tab, "item": item, "action": action}
        if qcode:
            e["questionnaire"] = qcode
        if gcode:
            e["guide"] = gcode
        detail = dict(detail or {})
        if tab == "policies" and "title" in detail:     # as policy_ingest wrote it: shown like the tab's own
            old, new = detail.pop("old", None) or {}, detail.pop("new", None) or {}
            e.update(question=detail.pop("title"), revised=new.get("revised"), old_revised=old.get("revised"),
                     affected=detail.pop("affected", (detail.get("rechecks") or {}).get("flagged", 0)))
            detail.pop("rechecks", None)
            detail.pop("embedded", None)
        for k, v in detail.items():
            if k == "was" or (k == "changed" and isinstance(v, list)):
                continue        # the row as it was: the database's record, not the tab's
            e[k] = v
        out.append(e)
    return out
