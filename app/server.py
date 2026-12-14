"""Readily web app: one page with four tabs, served with the API it calls.

    .venv/Scripts/python.exe -m uvicorn app.server:app --port 8000       # from readily-module-2/

Anyone with the link can look. Anything that spends money (Reed calls) or changes saved work
(uploads, rule edits, Alex's decisions) needs the passcode, sent as the X-Passcode header.
The passcode comes from APP_PASSCODE (environment, or readily-module-2/.env); with none set,
those actions are refused. One paid or long job runs at a time; its progress is polled.
"""
from __future__ import annotations

import hmac, os, sys, threading, time, traceback, uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "readily"))
import persist  # noqa: E402
persist.start(ROOT / "data")   # live site only: bring back saved work before anything reads it
import guide_update as gu  # noqa: E402
import questionnaire_app as qa  # noqa: E402
import policies_app as pa  # noqa: E402
pa.start()   # on Postgres (DATABASE_URL): Reed's saved answers and spend in the main database

STATIC = Path(__file__).parent / "static"
MAX_PDF = 40 * 1024 * 1024



@asynccontextmanager
async def lifespan(_app):
    yield
    persist.flush()   # stopping (a deploy or restart): save what was done since the last save
    pa.stop_worker()  # on Postgres: the vector database worker finishes what it is applying


app = FastAPI(title="Readily", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=2000)   # a questionnaire view is ~1 MB of JSON, ~10x smaller zipped


@app.middleware("http")
async def revalidate_page(request, call_next):
    """The page and its scripts must always come from the same deploy: a browser that kept an old
    index.html but fetched a new app.js would break. no-cache makes it ask every time; an unchanged
    file costs only a 304 (StaticFiles sends an ETag), so loading stays fast."""
    resp = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


# ---------------------------------------------------------------- passcode
def _passcode() -> str:
    v = os.environ.get("APP_PASSCODE", "")
    if not v and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            k, _, val = line.partition("=")
            if k.strip() == "APP_PASSCODE":
                v = val.strip().strip("'\"")
    return v


def need_passcode(given: str | None) -> None:
    real = _passcode()
    if not real:
        raise HTTPException(403, "No passcode is set on the server (APP_PASSCODE), so paid and saving actions are off.")
    if not given or not hmac.compare_digest(given.encode(), real.encode()):
        raise HTTPException(401, "Wrong or missing passcode.")


class Passcode(BaseModel):
    passcode: str


@app.post("/api/unlock")
def unlock(body: Passcode):
    need_passcode(body.passcode)
    return {"ok": True}


# ---------------------------------------------------------------- jobs (one at a time)
JOBS: dict[str, dict] = {}
_JOB_LOCK = threading.Lock()


def start_job(kind: str, label: str, fn, **meta) -> dict:
    with _JOB_LOCK:
        busy = next((j for j in JOBS.values() if j["status"] == "running"), None)
        if busy:
            raise HTTPException(409, f"Another job is running: {busy['label']}. Wait for it to finish.")
        jid = uuid.uuid4().hex[:10]
        job = {"id": jid, "kind": kind, "label": label, "status": "running", "done": 0, "total": 0,
               "message": "Starting", "spent": 0.0, "started": time.strftime("%H:%M:%S"), "result": None,
               "error": None, **meta}
        JOBS[jid] = job

    def progress(**kw):
        job.update({k: v for k, v in kw.items() if v is not None})

    def run():
        try:
            job["result"] = fn(progress)
            job["status"] = "done"
            notice = job["result"].get("notice") if isinstance(job["result"], dict) else None
            job["message"] = notice or "Finished"
        except Exception as e:
            traceback.print_exc()
            job["status"] = "failed"   # a ValueError is a message for Alex; anything else is a bug
            job["error"] = str(e) if type(e) is ValueError else f"{type(e).__name__}: {e}"
        job["ended"] = time.strftime("%H:%M:%S")

    threading.Thread(target=run, daemon=True).start()
    return job


@app.get("/api/health")
def health():
    """For uptime checks: the app answers, and whether saved work is being kept (see readily/persist.py)."""
    return {"ok": True, "saving": persist.STATUS}


@app.get("/api/jobs")
def jobs():
    return sorted(JOBS.values(), key=lambda j: j["started"], reverse=True)[:10]


@app.get("/api/jobs/{jid}")
def job(jid: str):
    if jid not in JOBS:
        raise HTTPException(404, "No such job")
    return JOBS[jid]


# ---------------------------------------------------------------- guides
def _guide(gid: str):
    try:
        return gu.gdir(gid)
    except KeyError:
        raise HTTPException(404, f"No Guide {gid}")


@app.get("/api/guides")
def guides():
    return gu.list_guides()


@app.post("/api/guides")
async def upload_guide(file: UploadFile = File(...), title: str = Form(...), program: str = Form(""),
                       x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    data = await file.read()
    if len(data) > MAX_PDF:
        raise HTTPException(413, "PDF is larger than 40 MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "That file is not a PDF")
    title = title.strip()[:120] or Path(file.filename or "Guide").stem
    holder = {}

    def fn(progress):
        holder["id"] = gu.add_guide(data, title, program.strip()[:20], progress)
        return {"guide": holder["id"], **gu.meta(holder["id"])}
    return start_job("upload", f"Reading {title}", fn)


@app.get("/api/guides/{gid}")
def guide(gid: str):
    _guide(gid)
    return gu.meta(gid)


@app.get("/api/guides/{gid}/outline")
def outline(gid: str):
    _guide(gid)
    return gu.outline(gid)


class Choice(BaseModel):
    mode: str
    marker: str | None = None
    sections: list[str] | None = None


@app.post("/api/guides/{gid}/plan")
def plan(gid: str, c: Choice):
    _guide(gid)
    try:
        return gu.plan(gid, c.mode, c.marker, c.sections)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/guides/{gid}/extract")
def extract(gid: str, c: Choice, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _guide(gid)
    if c.mode == "sections" and not c.sections:
        raise HTTPException(400, "Tick at least one section")
    return start_job("extract", f"Extracting rules from {gu.meta(gid)['title']}",
                     lambda progress: gu.extract(gid, c.mode, c.marker, c.sections, progress), guide=gid)


# ---------------------------------------------------------------- rules
@app.get("/api/guides/{gid}/rules")
def rules(gid: str):
    _guide(gid)
    return gu.rules_view(gid)


@app.get("/api/guides/{gid}/rules.docx")
def rules_docx(gid: str):
    _guide(gid)
    return Response(gu.rules_docx(gid),
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="{gid}-rules.docx"'})


class RuleFields(BaseModel):
    question: str | None = None
    obligation: str | None = None
    elements: list[str] | None = None
    aliases: list[str] | None = None
    strength: str | None = None
    scope: str | None = None
    sources: list[str] | None = None


STRENGTHS = {"must", "must_not", "expected", "should", "may", "right", "exempt", "change", "scope"}


def _fields(f: RuleFields) -> dict:
    out = {k: v for k, v in f.model_dump().items() if v is not None}
    if "strength" in out and out["strength"] not in STRENGTHS:
        raise HTTPException(400, f"strength must be one of {sorted(STRENGTHS)}")
    if "question" in out and not out["question"].strip():
        raise HTTPException(400, "The question cannot be empty")
    if "elements" in out:
        out["elements"] = [e.strip() for e in out["elements"] if e.strip()]
    return out


@app.put("/api/guides/{gid}/rules/{rule_id}")
def edit_rule(gid: str, rule_id: str, f: RuleFields, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _guide(gid)
    try:
        return gu.edit_rule(gid, rule_id, _fields(f))
    except KeyError:
        raise HTTPException(404, f"No rule {rule_id}")


@app.post("/api/guides/{gid}/parts/{part}/rules")
def add_rule(gid: str, part: str, f: RuleFields, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _guide(gid)
    fields = _fields(f)
    if not fields.get("question"):
        raise HTTPException(400, "Write the question the P&P should answer")
    return gu.add_rule(gid, part, fields)


@app.delete("/api/guides/{gid}/rules/{rule_id}")
def delete_rule(gid: str, rule_id: str, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _guide(gid)
    try:
        gu.delete_rule(gid, rule_id)
    except KeyError:
        raise HTTPException(404, f"No rule {rule_id}")
    return {"ok": True}


# ---------------------------------------------------------------- check
class Tiers(BaseModel):
    tiers: list[str]


def _tiers(t: Tiers) -> list[str]:
    bad = set(t.tiers) - set(gu.TIER_NAMES)
    if bad or not t.tiers:
        raise HTTPException(400, f"tiers must be some of {list(gu.TIER_NAMES)}")
    return t.tiers


@app.post("/api/guides/{gid}/check/estimate")
def check_estimate(gid: str, t: Tiers):
    _guide(gid)
    out = gu.to_check(gid, _tiers(t))
    out.pop("ids")
    return out


@app.post("/api/guides/{gid}/check")
def check(gid: str, t: Tiers, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _guide(gid)
    tiers = _tiers(t)
    return start_job("check", f"Checking rules against the policies ({gu.meta(gid)['title']})",
                     lambda progress: gu.check(gid, tiers, progress), guide=gid)


# ---------------------------------------------------------------- results and decisions
@app.get("/api/guides/{gid}/results")
def results(gid: str):
    _guide(gid)
    return gu.results(gid)


@app.get("/api/guides/{gid}/results.csv")
def results_csv(gid: str):
    _guide(gid)
    return PlainTextResponse(gu.results_csv(gid), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{gid}-gaps.csv"'})


class Decision(BaseModel):
    action: str                 # accept | change | undo
    verdict: str | None = None
    note: str = ""


@app.post("/api/guides/{gid}/decisions/{rule_id}")
def decide(gid: str, rule_id: str, d: Decision, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _guide(gid)
    try:
        return gu.decide(gid, rule_id, d.action, d.verdict, d.note.strip()[:2000])
    except KeyError:
        raise HTTPException(404, f"Rule {rule_id} has no check yet")
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/journal")
def journal():
    return list(reversed(gu.read_journal()))


# ---------------------------------------------------------------- questionnaires
def _q(qid: str):
    try:
        return qa.qdir(qid)
    except KeyError:
        raise HTTPException(404, f"No questionnaire {qid}")


@app.get("/api/questionnaires")
def questionnaires():
    return qa.list_all()


@app.get("/api/questionnaires/{qid}")
def questionnaire(qid: str):
    _q(qid)
    return qa.view(qid)


@app.post("/api/questionnaires")
async def upload_questionnaire(file: UploadFile = File(...), title: str = Form(...),
                               apl: UploadFile | None = File(None), x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    data = await file.read()
    apl_data = await apl.read() if apl is not None and apl.filename else None
    for d in (data, apl_data):
        if d is None:
            continue
        if len(d) > MAX_PDF:
            raise HTTPException(413, "PDF is larger than 40 MB")
        if not d.startswith(b"%PDF"):
            raise HTTPException(400, "That file is not a PDF")
    title = title.strip()[:120] or Path(file.filename or "Questionnaire").stem

    def fn(progress):
        qid = qa.add_questionnaire(data, title, apl_data, progress)
        return {"questionnaire": qid, **qa.meta(qid)}
    return start_job("upload", f"Reading {title}", fn)


class NewQuestion(BaseModel):
    text: str
    reference: str = ""


@app.post("/api/questionnaires/my-questions/questions")
def add_question(q: NewQuestion, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    if len(q.text.strip()) < 15:
        raise HTTPException(400, "Write the full question, e.g. 'Does the P&P state that …?'")
    return qa.add_question(q.text[:3000], q.reference[:200])


class Numbers(BaseModel):
    questions: list[int] | None = None      # None: every question not answered yet


@app.post("/api/questionnaires/{qid}/estimate")
def q_estimate(qid: str, b: Numbers):
    _q(qid)
    return qa.estimate(qid, b.questions)


@app.post("/api/questionnaires/{qid}/answer")
def q_answer(qid: str, b: Numbers, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _q(qid)
    if not qa.estimate(qid, b.questions)["count"]:
        raise HTTPException(400, "Nothing to answer: every question already has an answer")
    return start_job("answer", f"Answering {qa.meta(qid)['title']}",
                     lambda progress: qa.answer(qid, b.questions, progress), questionnaire=qid)


class QDecision(BaseModel):
    action: str                         # accept | change | undo
    verdict: str | None = None
    citations: list[str] | None = None
    note: str = ""


@app.post("/api/questionnaires/{qid}/decisions/{n}")
def q_decide(qid: str, n: int, d: QDecision, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _q(qid)
    try:
        return qa.decide(qid, n, d.action, d.verdict, d.citations, d.note.strip()[:2000])
    except KeyError:
        raise HTTPException(404, f"Q{n} has no answer yet")
    except ValueError as e:
        raise HTTPException(400, str(e))


class Header_(BaseModel):
    plan_name: str
    county: str


@app.put("/api/questionnaires/{qid}/header")
def q_header(qid: str, b: Header_, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _q(qid)
    return qa.set_header(qid, b.plan_name, b.county)


@app.get("/api/questionnaires/{qid}/form.pdf")
def q_form(qid: str):
    _q(qid)
    try:
        pdf = qa.fill_form(qid)
    except ValueError as e:
        raise HTTPException(409, str(e))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{qid}-filled.pdf"'})


@app.get("/api/questionnaires/{qid}/answers.csv")
def q_csv(qid: str):
    _q(qid)
    return PlainTextResponse(qa.answers_csv(qid), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{qid}-answers.csv"'})


# ---------------------------------------------------------------- policies
def _pid(pid: str) -> str:
    if not pa.PID.match(pid or "") or pid not in pa.policies():
        raise HTTPException(404, f"No policy {pid} in the library")
    return pid


@app.get("/api/policies")
def policies():
    return pa.list_view()


@app.get("/api/policies/{pid}")
def policy(pid: str):
    return pa.policy_view(_pid(pid))


@app.get("/api/policies/{pid}/pdf")
def policy_pdf(pid: str):
    f = pa.pdf_of(_pid(pid))
    if not f:
        raise HTTPException(404, "Only PDFs added on this page are kept here.")
    return FileResponse(f, media_type="application/pdf", filename=f.name, content_disposition_type="inline")


@app.post("/api/policies/preview")
async def policy_preview(file: UploadFile = File(...), x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    data = await file.read()
    if len(data) > MAX_PDF:
        raise HTTPException(413, "PDF is larger than 40 MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "That file is not a PDF")
    name = file.filename or "policy.pdf"

    def fn(progress):
        progress(message="Reading the PDF and splitting it into clauses (about 20 seconds for 10 pages)")
        return pa.preview(data, name)
    return start_job("policy-preview", f"Reading {Path(name).name[:80]}", fn)


class Apply(BaseModel):
    token: str
    note: str = ""


@app.post("/api/policies/apply")
def policy_apply(b: Apply, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    s = gu._read(pa.STAGE / b.token / "split.json", None) if pa.re.fullmatch(r"[0-9a-f]{12}", b.token) else None
    if not s:
        raise HTTPException(404, "That upload is no longer waiting. Upload the PDF again.")
    pid = s["policy"]["policy"]
    return start_job("policy", f"{'Replacing' if pid in pa.policies() else 'Adding'} {pid}",
                     lambda progress: pa.apply(b.token, b.note.strip()[:1000], progress), policy=pid)


@app.delete("/api/policies/preview/{token}")
def policy_discard(token: str, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    pa.discard(token)
    return {"ok": True}


class Note(BaseModel):
    note: str = ""


@app.post("/api/policies/{pid}/retire")
def policy_retire(pid: str, b: Note, x_passcode: str | None = Header(None)):
    need_passcode(x_passcode)
    _pid(pid)
    return start_job("policy", f"Retiring {pid}",
                     lambda progress: pa.retire(pid, b.note.strip()[:1000], progress), policy=pid)


# ---------------------------------------------------------------- page
@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
