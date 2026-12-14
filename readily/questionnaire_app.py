"""The questionnaire workflow behind the app's "Questionnaire" tab.

A questionnaire (a DHCS form of Yes/No questions, each with a Citation line) is answered
against the P&Ps, then Alex reviews every answer:

  1. answers     each question: its APL passage, its parts (Haiku), search + verdict (Sonnet)
  2. review      Alex accepts the verdict or changes it, and ticks the clauses to cite;
                 the model's own citations start ticked, the other clauses it read start unticked
  3. form        when every question is approved, the form's Yes/No boxes and Citation lines
                 are filled from her decisions (covered = Yes; partly / not covered / conflict = No)
  4. email       a draft to her manager about the questions the P&Ps do not fully meet

Each questionnaire has its own folder, data/app/questionnaires/<id>/:

  meta.json       title, APL, plan name and county for the form header, how the answers were made
  questions.json  [{n, text, reference}]
  form.pdf        the blank form, if it was uploaded as a fillable PDF
  form_map.json   question number -> its Yes box, No box and Citation field (found by position)
  passages.json   question number -> the APL text it was written from (if the APL was given)
  parts.json      question text -> its parts with roles
  answers.json    [answer per question], as run_questionnaire.py writes them
  review.json     question number -> Alex's decision: action, verdict, cited clauses, note

Every decision also goes to the shared journal (guide_update.journal), for the Profile tab.
The hospice questionnaire (APL 25-008) is filled from the command-line run the first time
the app starts, so its 64 answers are not paid for again.
"""
from __future__ import annotations

import csv, io, re, shutil, time
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))

import guide_update as gu  # noqa: E402  (storage helpers, journal, lock, suggested_home)
from guide_update import _read, _write, LOCK, journal, DATA, ROOT  # noqa: E402

QDIR = DATA / "questionnaires"
STAGING = DATA / "staging"        # an upload is read here and moved into QDIR only if it reads cleanly
DEFAULT_ID = "dhcs-hospice-apl25-008"
MINE_ID = "my-questions"
VERDICT_MODEL, VERDICT_EFFORT = "sonnet-5-5", "medium"
SPLIT_MODEL = "haiku-5-5"
VERDICTS = ("covered", "partial", "not_covered", "conflict")
PLAN_NAME, COUNTY = "CalOptima Health", "Orange"


def answer_of(verdict: str) -> str:
    return "Yes" if verdict == "covered" else "No"


# ---------------------------------------------------------------- storage
def qdir(qid: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]{1,60}", qid or ""):
        raise KeyError(qid)
    d = QDIR / qid
    if not gu._exists(d):
        raise KeyError(qid)
    return d


def meta(qid: str) -> dict:
    return _read(qdir(qid) / "meta.json", {})


def _new_id(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "questionnaire"
    qid, k = base, 2
    while (QDIR / qid).exists() or gu._exists(QDIR / qid):
        qid, k = f"{base}-{k}", k + 1
    return qid


def list_all() -> list[dict]:
    seed_default()
    out = []
    for qid in gu._ids(QDIR):
        f = QDIR / qid / "meta.json"
        m = _read(f, {})
        qs = _read(f.parent / "questions.json", [])
        ans = _read(f.parent / "answers.json", [])
        rev = _read(f.parent / "review.json", {})
        out.append({**{k: m.get(k) for k in ("id", "title", "apl", "added", "status", "has_form")},
                    "questions": len(qs), "answered": len(ans), "approved": len(rev)})
    out.sort(key=lambda m: (m["id"] != DEFAULT_ID, m["id"] == MINE_ID, m.get("added") or ""))
    return out


# ---------------------------------------------------------------- the form
def map_form(pdf: Path) -> dict:
    """Find each question's Yes box, No box and Citation field by where they sit on the page.

    The DHCS form prints "Yes", "No" and "Citation:" under every question. The k-th
    "Citation:" label belongs to question k (the count must equal the questions). The field
    just right of the label is its Citation line, and the two check boxes on the line above
    are Yes (left) and No (right); when a question runs over a page break those boxes are at
    the foot of the page before. Radio buttons under the boxes are mapped the same way and
    set to match. Field names are not used: they do not follow the question numbers."""
    import pymupdf
    doc = pymupdf.open(stream=Path(pdf).read_bytes(), filetype="pdf")  # read into memory: no open file left behind
    mid = lambda r: (r.y0 + r.y1) / 2
    labels, pairs, header = [], {"CheckBox": [], "RadioButton": []}, {}
    for pno, page in enumerate(doc):
        ws = list(page.widgets())
        # one label in the DHCS form has no colon, so match the word, at the left margin
        for w in page.get_text("words"):
            if w[4] in ("Citation:", "Citation") and w[0] < 60:
                lab = pymupdf.Rect(w[:4])
                cy = mid(lab)
                c = [x for x in ws if x.field_type_string == "Text" and lab.x1 - 20 <= x.rect.x0 <= lab.x1 + 60
                     and x.rect.y0 - 6 <= cy <= x.rect.y1 + 6]
                cit = min(c, key=lambda x: abs(mid(x.rect) - cy), default=None)
                labels.append((pno, cy, cit and cit.field_name))
        for kind in pairs:                     # a Yes box (left column) with the No box level with it
            left = [x for x in ws if x.field_type_string == kind and 20 <= x.rect.x0 <= 70]
            right = [x for x in ws if x.field_type_string == kind and 75 <= x.rect.x0 <= 125]
            for a in left:
                b = min(right, key=lambda x: abs(mid(x.rect) - mid(a.rect)), default=None)
                if b is not None and abs(mid(b.rect) - mid(a.rect)) < 10:
                    pairs[kind].append((pno, mid(a.rect), (a.field_name, a.on_state()), (b.field_name, b.on_state())))
        if pno == 0:
            for key, text in (("plan_name", "PLAN NAME:"), ("county", "COUNTY")):
                hit = page.search_for(text)
                if hit:
                    r = hit[0]
                    cy = (r.y0 + r.y1) / 2
                    c = [w for w in ws if w.field_type_string == "Text" and w.rect.x0 >= r.x1 - 10
                         and w.rect.y0 - 4 <= cy <= w.rect.y1 + 4]
                    if c:
                        header[key] = min(c, key=lambda w: w.rect.x0).field_name
    labels.sort(key=lambda t: (t[0], t[1]))

    def above(kind, pno, cy):
        """The pair just above a label: same page within 32pt, or the foot of the page before."""
        c = [p for p in pairs[kind] if (p[0] == pno and cy - 32 <= p[1] <= cy)
             or (p[0] == pno - 1 and p[1] > doc[pno - 1].rect.height - 120 and cy < 90)]
        return max(c, key=lambda p: (p[0], p[1]), default=None)
    rows = []
    for pno, cy, cit in labels:
        box, rad = above("CheckBox", pno, cy), above("RadioButton", pno, cy)
        rows.append({"page": pno, "citation": cit, "yes": box and box[2][0], "no": box and box[3][0],
                     "box_page": box and box[0], "radio": rad and rad[2][0], "radio_page": rad and rad[0],
                     "radio_yes": rad and rad[2][1], "radio_no": rad and rad[3][1], "y": round(cy)})
    names = [r[k] for r in rows for k in ("citation", "yes", "no")]
    ok = bool(rows) and all(names) and len(set(names)) == len(names)
    return {"ok": ok, "questions": {str(k): r for k, r in enumerate(rows, 1)}, "header": header,
            "count": len(rows)}


def citation_line(qid: str, n: int, ids: list[str]) -> str:
    """'GG.1503 II.D (p. 2), II.F.3 (pp. 3-4); GG.1354 III.A.1 (p. 5)', in the order ticked."""
    opts = {o["id"]: o for o in options(qid, n)}
    by_pol: dict[str, list[str]] = {}
    for i in ids:
        o = opts.get(i) or {"id": i, "policy": i.split(":")[0], "pages": []}
        sec = i.split(":", 1)[1] if ":" in i else i
        if sec.startswith("def:"):                 # a defined term in the policy's glossary
            sec = "Glossary: " + sec[4:]
        p = o.get("pages") or []
        pg = "" if not p else (f" (p. {p[0]})" if p[0] == p[-1] else f" (pp. {p[0]}-{p[-1]})")
        by_pol.setdefault(o["policy"], []).append(sec + pg)
    return "; ".join(f"{pol} {', '.join(s)}" for pol, s in by_pol.items())


def fill_form(qid: str) -> bytes:
    """The form with every approved answer filled in. Refuses until all are approved."""
    import pymupdf
    d = qdir(qid)
    m = meta(qid)
    fmap = _read(d / "form_map.json", {})
    if not m.get("has_form") or not fmap.get("ok"):
        raise ValueError("This questionnaire has no fillable form. Export the answers as CSV instead.")
    v = view(qid)
    todo = [r["n"] for r in v["rows"] if not r["review"]]
    if todo:
        raise ValueError(f"{len(todo)} questions are not approved yet (first: Q{todo[0]}).")
    want: dict[str, object] = {}        # field name -> value
    radio: dict[tuple, str] = {}        # (page, field name) -> on-state to switch on
    for r in v["rows"]:
        f = fmap["questions"].get(str(r["n"]))
        if not f:
            continue
        yes = r["review"]["answer"] == "Yes"
        want[f["yes"]], want[f["no"]] = yes, not yes
        want[f["citation"]] = citation_line(qid, r["n"], r["review"]["citations"])
        if f.get("radio"):
            radio[(f["radio_page"], f["radio"])] = f["radio_yes"] if yes else f["radio_no"]
    for key, val in (("plan_name", m.get("plan_name") or PLAN_NAME), ("county", m.get("county") or COUNTY)):
        if fmap["header"].get(key):
            want[fmap["header"][key]] = val
    doc = pymupdf.open(str(d / "form.pdf"))
    for pno, page in enumerate(doc):
        for w in page.widgets():
            name = w.field_name
            if w.field_type_string == "RadioButton":
                # switch on only the matching button; turning its partner off would clear the group
                if (pno, name) in radio and w.on_state() == radio[(pno, name)]:
                    w.field_value = True
                    w.update()
            elif name in want:
                val = want[name]
                if w.field_type_string == "CheckBox":
                    w.field_value = w.on_state() if val else "Off"
                else:
                    base = w.text_fontsize or 12.0   # the form's own size; smaller only if it will not fit
                    room = w.rect.width - 6
                    w.field_value = str(val)
                    w.text_font = "Helv"
                    w.text_fontsize = max(6.0, min(base, base * room / max(1.0, pymupdf.get_text_length(str(val), "helv", base))))
                w.update()
    return doc.tobytes(garbage=3, deflate=True)


# ---------------------------------------------------------------- adding questionnaires
def seed_default() -> None:
    """The hospice questionnaire with the locked command-line answers, once."""
    d = QDIR / DEFAULT_ID
    if gu.on_db() or (d / "meta.json").exists():     # on Postgres the import brought it (db_import)
        return
    src = ROOT / "data" / "questionnaire"
    form = ROOT.parent / "Regulatory Questionnaire.pdf"
    if not (src / "questions.json").exists() or not (src / "answers.sonnet-5-5.json").exists():
        return
    from split_query import load_parts
    with LOCK:
        d.mkdir(parents=True, exist_ok=True)
        qs = _read(src / "questions.json", [])
        _write(d / "questions.json", qs)
        shutil.copyfile(src / "answers.sonnet-5-5.json", d / "answers.json")
        passages = _read(ROOT / "data" / "apl" / "APL25-008.passages.json", {})
        _write(d / "passages.json", passages)
        allparts = load_parts()
        _write(d / "parts.json", {q["text"]: allparts[q["text"]] for q in qs if q["text"] in allparts})
        has_form = form.exists()
        if has_form:
            shutil.copyfile(form, d / "form.pdf")
            _write(d / "form_map.json", map_form(d / "form.pdf"))
        _write(d / "review.json", {})
        _write(d / "meta.json", {
            "id": DEFAULT_ID, "title": "DHCS Regulatory Questionnaire: Hospice (APL 25-008)",
            "apl": "APL 25-008", "added": time.strftime("%Y-%m-%d %H:%M"), "status": "ready",
            "has_form": has_form and _read(d / "form_map.json", {}).get("ok", False),
            "plan_name": PLAN_NAME, "county": COUNTY,
            # the names the command-line run used, so a re-run reuses its saved Reed answers
            "source_fmt": "DHCS Regulatory Questionnaire Q{n} (APL 25-008)", "step_fmt": "questionnaire.Q{n}",
            "note": "answers from the first full run (small pieces + whole items + link)"})


def add_questionnaire(pdf: bytes, title: str, apl_pdf: bytes | None, progress=lambda **k: None) -> str:
    """Save an uploaded questionnaire (and its APL), read its questions and map its form. Free.

    Everything is read in a staging folder first. If anything cannot be read, the folder is removed
    and a ValueError explains why in plain words (the job shows it), so the list never holds a
    half-read questionnaire."""
    import parse_questionnaire, apl as aplmod
    qid = _new_id(title)
    d = STAGING / f"q-{qid}-{int(time.time() * 1000)}"
    d.mkdir(parents=True)
    try:
        (d / "form.pdf").write_bytes(pdf)
        m = {"id": qid, "title": title, "apl": None, "added": time.strftime("%Y-%m-%d %H:%M"), "status": "reading",
             "has_form": False, "plan_name": PLAN_NAME, "county": COUNTY,
             "source_fmt": title + " Q{n}", "step_fmt": f"questionnaire.{qid}.Q{{n}}"}
        progress(message="Reading the questions")
        try:
            qs = parse_questionnaire.parse(d / "form.pdf")
        except ValueError:
            raise
        except Exception as e:
            raise ValueError("The PDF could not be opened. It may be damaged; try saving it again.") from e
        _write(d / "questions.json", qs)
        progress(message="Finding the Yes / No boxes and Citation lines")
        fmap = map_form(d / "form.pdf")
        _write(d / "form_map.json", fmap)
        m["has_form"] = fmap["ok"] and fmap["count"] == len(qs)
        passages, apl_note = {}, None
        if apl_pdf:
            progress(message="Reading the APL and matching each question to the text it came from")
            (d / "apl.pdf").write_bytes(apl_pdf)
            try:
                a = aplmod.parse(d / "apl.pdf")
            except Exception as e:
                raise ValueError("The APL PDF could not be opened. It may be damaged; try saving it again.") from e
            passages, apl_note = check_apl(a, qs, aplmod.match_all)
            m["apl"] = a["id"]
            m["source_fmt"] = f"{title} Q{{n}} ({a['id']})"
        else:
            apl_note = missing_apl_note(qs)
        _write(d / "passages.json", passages)
        _write(d / "parts.json", {})
        _write(d / "answers.json", [])
        _write(d / "review.json", {})
        m.update(status="ready", questions=len(qs),
                 apl_matched=sum(1 for p in passages.values() if p.get("found")), apl_note=apl_note,
                 form_note=None if m["has_form"] else
                 (f"Found {fmap['count']} Citation lines for {len(qs)} questions, so the form cannot be filled "
                  "automatically. Answers can still be exported as CSV."))
        _write(d / "meta.json", m)
        with LOCK:
            if (QDIR / qid).exists() or gu._exists(QDIR / qid):   # another upload took the name meanwhile
                qid = m["id"] = _new_id(title)
                m["step_fmt"] = f"questionnaire.{qid}.Q{{n}}"
                _write(d / "meta.json", m)
            QDIR.mkdir(parents=True, exist_ok=True)
            if gu.on_db():                     # the records to the database, the PDFs to its folder
                gu._write_all(QDIR / qid, {f.stem: _read(f, None) for f in
                                           sorted(d.glob("*.json"), key=lambda f: f.stem != "meta")})
                (QDIR / qid).mkdir()
                for f in d.glob("*.pdf"):
                    shutil.move(str(f), str(QDIR / qid / f.name))
            else:
                d.rename(QDIR / qid)
    except ValueError as e:
        raise ValueError(f"I couldn't read \u201c{title}\u201d as a questionnaire. {e}") from e
    finally:
        shutil.rmtree(d, ignore_errors=True)  # gone already after a successful move
    return qid


APL_NO = re.compile(r"APL\s*(\d{2}-\d{3})")


def check_apl(a: dict, qs: list[dict], match_all) -> tuple[dict, str | None]:
    """The second upload must be the APL the questions cite. Refused if it has no APL number or a
    different one; a warning (shown on the questionnaire) if under half its questions find their text."""
    cited = sorted({f"APL {n}" for q in qs for n in APL_NO.findall(q.get("reference") or "")})
    if not APL_NO.fullmatch(a["id"]):
        raise ValueError("The file added as the APL does not look like an All Plan Letter: no "
                         "\u201cALL PLAN LETTER 25-008\u201d-style number was found on its first page. "
                         "Upload again with the right APL, or without one.")
    if a["id"] not in cited:
        which = ", ".join(cited) if cited else "no APL"
        raise ValueError(f"The questions cite {which}, but the file added as the APL is {a['id']}. "
                         "Upload again with the right APL, or without one.")
    passages = match_all(a, qs)
    found = sum(1 for p in passages.values() if p.get("found"))
    note = None
    if found * 2 < len(passages):
        note = (f"Only {found} of the {len(passages)} questions that cite {a['id']} were matched to its text. "
                "The others are answered without the APL passage. Check that this is the right version "
                "of the APL.")
    return passages, note


def missing_apl_note(qs: list[dict]) -> str | None:
    """Questions that cite an APL, uploaded without it. Reed then reads only the question's own
    words, so a question that points to something spelled out in the APL (such as "one of the two
    listed circumstances") cannot be checked fully, and its answer can differ from a run with it."""
    cited = sorted({f"APL {n}" for q in qs for n in APL_NO.findall(q.get("reference") or "")})
    if not cited:
        return None
    which = " and ".join(cited)
    return (f"These questions cite {which}, but no APL was added when this questionnaire was uploaded. "
            "Reed answers from the question's own words, so a question that points to something spelled out "
            "in the APL (such as \u201cone of the two listed circumstances\u201d) cannot be checked fully, and "
            "its answer may differ from one made with the APL. For the most exact answers, upload the "
            f"questionnaire again together with the {which} PDF.")


def add_question(text: str, reference: str = "") -> dict:
    """A question Alex types in. Kept in 'My questions' (no form)."""
    d = QDIR / MINE_ID
    with LOCK:
        if not gu._exists(d):
            d.mkdir(parents=True, exist_ok=True)
            gu._write_all(d, {"meta": {"id": MINE_ID, "title": "My questions", "apl": None,
                                       "added": time.strftime("%Y-%m-%d %H:%M"), "status": "ready",
                                       "has_form": False, "source_fmt": "Question from Alex Q{n}",
                                       "step_fmt": "mine.Q{n}"},
                              "questions": [], "answers": [], "review": {}, "parts": {}, "passages": {}})
        qs = _read(d / "questions.json", [])
        q = {"n": max((x["n"] for x in qs), default=0) + 1, "text": text.strip(), "reference": reference.strip()}
        _write(d / "questions.json", qs + [q])
    journal({"tab": "questionnaire", "questionnaire": MINE_ID, "item": f"Q{q['n']}", "action": "add question",
             "question": q["text"]})
    return q


# ---------------------------------------------------------------- answering (paid)
def _passage(qid: str, n: int) -> dict | None:
    p = _read(qdir(qid) / "passages.json", {}).get(str(n))
    return {**p, "document": meta(qid).get("apl") or "APL"} if p and p.get("found") else None


def estimate(qid: str, ns: list[int] | None = None) -> dict:
    from llm import PRICES
    from run_questionnaire import VERDICT_TOKENS_IN, VERDICT_TOKENS_OUT, SPLIT_TOKENS_OUT
    from split_query import SYSTEM_ROLES, roles_input
    d = qdir(qid)
    qs = _read(d / "questions.json", [])
    done = {a["n"] for a in _read(d / "answers.json", [])}
    todo = [q for q in qs if (q["n"] in ns if ns else q["n"] not in done)]
    parts = _read(d / "parts.json", {})
    ps, pv = PRICES[SPLIT_MODEL], PRICES[VERDICT_MODEL]
    split = sum(((len(SYSTEM_ROLES) + len(roles_input(q["text"], _passage(qid, q["n"])))) / 4 * 1.3 * ps["in"]
                 + SPLIT_TOKENS_OUT * ps["out"]) / 1e6 for q in todo if q["text"] not in parts)
    verdict = len(todo) * (VERDICT_TOKENS_IN * pv["in"] + VERDICT_TOKENS_OUT * pv["out"]) / 1e6
    return {"questions": [q["n"] for q in todo], "count": len(todo), "answered": len(done),
            "usd": round(split + verdict, 2), "usd_high": round((split + verdict) * 1.4, 2),
            "model": VERDICT_MODEL, "split_model": SPLIT_MODEL}


def answer(qid: str, ns: list[int] | None, progress) -> dict:
    """Answer the questions not answered yet (or the ones named). Saved after each question."""
    from llm import Reed
    from split_query import split_roles
    d = qdir(qid)
    m = meta(qid)
    todo = estimate(qid, ns)["questions"]
    qs = {q["n"]: q for q in _read(d / "questions.json", [])}
    progress(total=len(todo), done=0, message="Loading the policy search (first time takes a minute)")
    splitter = Reed(SPLIT_MODEL, "low")
    judge = gu._judge(VERDICT_MODEL, VERDICT_EFFORT)
    spent = 0.0
    for k, n in enumerate(todo, 1):
        q = qs[n]
        psg = _passage(qid, n)
        with LOCK:
            parts = _read(d / "parts.json", {})
        if q["text"] not in parts:
            progress(message=f"Q{n}: splitting the question into parts")
            split_roles(splitter, q["text"], psg, parts, save_to=None)
            with LOCK:
                stored = _read(d / "parts.json", {})
                stored[q["text"]] = parts[q["text"]]
                _write(d / "parts.json", stored)
        progress(message=f"Q{n}: searching the P&Ps and judging: {q['text'][:100]}")
        r = judge.run(q["text"], m["source_fmt"].format(n=n), step=m["step_fmt"].format(n=n),
                      elements=parts[q["text"]], passage=psg)
        spent += r.get("cost_usd") or 0
        with LOCK:
            ans = {a["n"]: a for a in _read(d / "answers.json", [])}
            ans[n] = {"n": n, "reference": q.get("reference", ""), "question": q["text"], "parts": parts[q["text"]],
                      "apl_passage": psg, "answered_at": time.strftime("%Y-%m-%d %H:%M:%S"), "model": VERDICT_MODEL, **r}
            _write(d / "answers.json", [ans[x] for x in sorted(ans)])
        progress(done=k, spent=round(spent + splitter.spent, 4))
    return {"answered": len(todo), "spent": round(spent + splitter.spent, 4)}


# ---------------------------------------------------------------- review
def policy_titles() -> dict:
    import policies_app as pa
    return pa.titles()


def options(qid: str, n: int, a: dict | None = None) -> list[dict]:
    """Clauses Alex can cite for a question: the model's citations first, then every other clause read."""
    if a is None:
        a = next((x for x in _read(qdir(qid) / "answers.json", []) if x["n"] == n), None)
    if not a:
        return []
    titles = policy_titles()
    read = {c["id"]: c for c in a.get("clauses") or []}
    quotes = {}
    for e in a.get("elements") or []:
        if e.get("clause_id") and e.get("quote"):
            quotes.setdefault(e["clause_id"], e["quote"])
    out, seen = [], set()
    for c in a.get("citations") or []:
        i = c["clause_id"]
        if i in seen:
            continue
        seen.add(i)
        out.append({"id": i, "policy": c["policy"], "title": c.get("title") or titles.get(c["policy"], ""),
                    "pages": c.get("pages") or (read.get(i) or {}).get("pages") or [], "model": True,
                    "general": bool(c.get("general")), "quote": c.get("quote") or quotes.get(i, ""),
                    "text": (read.get(i) or {}).get("text", ""), "heading": (read.get(i) or {}).get("heading", "")})
    for i, c in read.items():
        if i in seen:
            continue
        seen.add(i)
        pol = i.split(":")[0]
        out.append({"id": i, "policy": pol, "title": titles.get(pol, ""), "pages": c.get("pages") or [],
                    "model": False, "general": False, "quote": quotes.get(i, ""), "text": c.get("text", ""),
                    "heading": c.get("heading", ""), "how": c.get("how")})
    return out


def view(qid: str) -> dict:
    d = qdir(qid)
    m = meta(qid)
    qs = _read(d / "questions.json", [])
    ans = {a["n"]: a for a in _read(d / "answers.json", [])}
    rev = _read(d / "review.json", {})
    log = gu._policy_log()
    rows = []
    for q in qs:
        a = ans.get(q["n"])
        r = rev.get(str(q["n"]))
        row = {"n": q["n"], "question": q["text"], "reference": q.get("reference", ""), "answered": bool(a),
               "review": r}
        if a:
            final = (r or {}).get("verdict") or a["verdict"]
            row.update({
                "model_verdict": a["verdict"], "model_answer": a["answer"], "verdict": final,
                "answer": answer_of(final), "explanation": a.get("explanation", ""),
                "elements": a.get("elements") or [], "general_only": a.get("general_only") or [],
                "apl_passage": a.get("apl_passage"), "options": options(qid, q["n"], a),
                "home": gu.suggested_home(a), "stale": bool(r) and r.get("model_verdict") != a["verdict"],
                "policy_changed": gu.policy_changed(a, a.get("answered_at"), log)})
        rows.append(row)
    if qid != MINE_ID and not m.get("apl") and not m.get("apl_note"):
        m = {**m, "apl_note": missing_apl_note(qs)}      # uploaded before this warning was saved
    fmap = _read(d / "form_map.json", {})
    answered = [x for x in rows if x["answered"]]
    return {"meta": m, "rows": rows,
            "counts": {"questions": len(rows), "answered": len(answered),
                       "approved": sum(1 for x in rows if x["review"]),
                       "yes": sum(1 for x in answered if x["answer"] == "Yes"),
                       "no": sum(1 for x in answered if x["answer"] == "No"),
                       "policy_changed": sum(1 for x in answered if x["policy_changed"])},
            "form": {"has_form": bool(m.get("has_form")), "mapped": fmap.get("count", 0),
                     "ready": bool(m.get("has_form")) and bool(rows) and all(x["review"] for x in rows)}}


def decide(qid: str, n: int, action: str, verdict: str | None, citations: list[str] | None, note: str) -> dict:
    d = qdir(qid)
    with LOCK:
        a = next((x for x in _read(d / "answers.json", []) if x["n"] == n), None)
        if a is None:
            raise KeyError(n)
        rev = _read(d / "review.json", {})
        if action == "undo":
            old = rev.pop(str(n), None)
            entry = {"tab": "questionnaire", "questionnaire": qid, "item": f"Q{n}", "action": "undo",
                     "question": a["question"], "from": (old or {}).get("verdict")}
            with gu.deciding(entry):
                _write(d / "review.json", rev)
            if not gu.on_db():
                journal(entry)
            return {}
        if action == "accept":
            verdict = a["verdict"]
        elif action == "change":
            if verdict not in VERDICTS:
                raise ValueError(f"verdict must be one of {VERDICTS}")
        else:
            raise ValueError(action)
        allowed = {o["id"] for o in options(qid, n, a)}
        cites = [c for c in dict.fromkeys(citations or []) if c in allowed]
        dec = {"action": action, "verdict": verdict, "answer": answer_of(verdict), "model_verdict": a["verdict"],
               "citations": cites, "note": note or "", "t": time.strftime("%Y-%m-%d %H:%M")}
        rev[str(n)] = dec
        model_cites = [c["clause_id"] for c in a.get("citations") or []]
        entry = {"tab": "questionnaire", "questionnaire": qid, "item": f"Q{n}", "action": action,
                 "question": a["question"], "model_verdict": a["verdict"], "verdict": verdict, "note": note or "",
                 "citations": cites, "citations_changed": sorted(set(cites) ^ set(model_cites))}
        with gu.deciding(entry):
            _write(d / "review.json", rev)
    if not gu.on_db():
        journal(entry)
    return dec


def set_header(qid: str, plan_name: str, county: str) -> dict:
    with LOCK:
        m = meta(qid)
        m["plan_name"], m["county"] = plan_name.strip()[:120], county.strip()[:120]
        _write(qdir(qid) / "meta.json", m)
    return m


def answers_csv(qid: str) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["question", "answer", "verdict", "Reed's verdict", "Alex", "note", "citation", "question text",
                "reference", "explanation", "suggested home"])
    for r in view(qid)["rows"]:
        if not r["answered"]:
            w.writerow([r["n"], "", "", "", "", "", "", r["question"], r["reference"], "not answered yet", ""])
            continue
        rv = r["review"] or {}
        cites = rv.get("citations") if rv else [o["id"] for o in r["options"] if o["model"]]
        w.writerow([r["n"], r["answer"], r["verdict"], r["model_verdict"], rv.get("action", ""), rv.get("note", ""),
                    citation_line(qid, r["n"], cites or []), r["question"], r["reference"], r["explanation"],
                    ", ".join(r["home"])])
    return buf.getvalue()
