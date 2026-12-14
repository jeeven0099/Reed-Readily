"""Questionnaires and their answers on Postgres (answers_db, with DATABASE_URL set): every question
is a row, and Reed's answer fills its columns, with one row per part of the question (met, not met,
conflict, the clause it cites and the quote) and one row per clause and definition Reed read.
Alex's decisions sit in the same row, and the database journals each change.

Needs READILY_TEST_DSN, like test_policies_app_pg.py, whose scratch schemas and app it uses.
Skipped when the variable is unset.
"""
import sys
from zoneinfo import ZoneInfo
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import answers_db as A  # noqa: E402
import guide_update as gu  # noqa: E402
import policies_app as pa  # noqa: E402
import questionnaire_app as qa  # noqa: E402
import test_policies_app_pg  # noqa: E402
from test_search_db import DSN  # noqa: E402

pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
app, dbs = test_policies_app_pg.app, test_policies_app_pg.dbs     # the scratch schemas and the app on them
QID = "hospice-check"

META = {"id": QID, "title": "Hospice check", "apl": None, "added": "2026-12-10 09:00", "status": "ready",
        "has_form": False, "plan_name": "CalOptima Health", "county": "Orange", "source_fmt": "Q{n}",
        "step_fmt": "{n}", "note": ""}
QUESTIONS = [{"n": 1, "text": "Is hospice covered for a terminally ill member?", "reference": "APL 25-008 p.2"},
             {"n": 2, "text": "Are ECM referrals answered in ten business days?", "reference": ""}]
PARTS = {QUESTIONS[0]["text"]: [{"text": "hospice is covered", "role": "core"}]}
PASSAGES = {"1": {"reference": "APL 25-008 p.2", "found": True, "weak_match": False, "by_heading": True,
                  "heading": "Coverage", "pages": [2], "passage": "MCPs must cover hospice.", "list": [],
                  "match": 0.82}}
ANSWER = {
    "n": 1, "reference": "APL 25-008 p.2", "question": QUESTIONS[0]["text"], "parts": PARTS[QUESTIONS[0]["text"]],
    "apl_passage": {**PASSAGES["1"], "document": "APL"}, "requirement": QUESTIONS[0]["text"], "source": "Q1",
    "rounds": 2, "looked_in": ["GG.1503"], "clauses_shown": ["GG.1503:0", "GG.1503:2"],
    "clauses": [{"id": "GG.1503:0", "how": "search", "via": None, "found": ["hospice"], "heading": "POLICY",
                 "pages": [1], "text": "Hospice care is covered for a terminally ill member"},
                {"id": "GG.1503:2", "how": "browse", "via": "GG.1503:0", "found": [], "heading": "PROCEDURE",
                 "pages": [1], "text": "Prior authorization is not required for hospice services"}],
    "definitions": [{"id": "GG.1503:def:Terminally Ill", "pages": [1], "source": "GG.1503",
                     "definition": "A medical prognosis of a life expectancy of twelve months or less"}],
    "words_read": 120, "cost_usd": 0.01234, "verdict": "partial", "model_verdict": "covered", "answer": "No",
    "explanation": "Coverage is stated; the twelve-month prognosis is not.",
    "elements": [{"element": "hospice is covered", "status": "met", "clause_id": "GG.1503:0",
                  "quote": "Hospice care is covered", "note": "", "general": False, "quote_verified": True,
                  "policy": "GG.1503", "title": "Hospice services", "pages": [1]},
                 {"element": "prognosis is twelve months", "status": "not_met", "clause_id": "", "quote": "",
                  "note": "only defined, never required", "general": False}],
    "element_problems": [], "general_only": [],
    "citations": [{"clause_id": "GG.1503:0", "part_id": None, "policy": "GG.1503", "title": "Hospice services",
                   "pages": [1], "quote": "Hospice care is covered", "general": False}],
    "answered_at": "2026-12-11 10:00:00", "model": "sonnet-5-5"}


@pytest.fixture
def q(app, monkeypatch, tmp_path):
    """A questionnaire with two questions, the first one answered by Reed."""
    monkeypatch.setattr(qa, "QDIR", tmp_path / "questionnaires")
    gu._write_all(qa.QDIR / QID, {"meta": META, "questions": QUESTIONS, "parts": PARTS, "passages": PASSAGES,
                                  "answers": [ANSWER], "review": {}})
    return app[0]


def journal(m):
    return m.execute("SELECT by, item, action, detail FROM journal ORDER BY id").fetchall()


def test_an_answer_is_kept_in_columns_and_rows_and_reads_back_the_same(q):
    m = q
    for name, want in (("meta", META), ("questions", QUESTIONS), ("parts", PARTS), ("passages", PASSAGES),
                       ("answers", [ANSWER]), ("review", {})):
        assert A.load(m, "questionnaire", QID, name) == want, name
    row = m.execute("""SELECT reed_verdict, reed_claimed, reed_answer, policies_used, policies_read, rounds,
                              array_length(clause_ids, 1), cost_usd::float
                         FROM questionnaire_questions WHERE n = 1""").fetchone()
    assert row == ("partial", "covered", "No", ["GG.1503 0"], ["GG.1503"], 2, 1, 0.01234)
    parts = m.execute("""SELECT text, status, cited, quote, array_length(clause_ids, 1)
                           FROM answer_parts ORDER BY ord""").fetchall()
    assert parts == [("hospice is covered", "met", "GG.1503:0", "Hospice care is covered", 1),
                     ("prognosis is twelve months", "not_met", "", "", None)]
    reads = m.execute("SELECT kind, ref, cardinality(clause_ids), cardinality(glossary_ids) FROM answer_reads "
                      "ORDER BY kind, ord").fetchall()
    assert reads == [("clause", "GG.1503:0", 1, 0), ("clause", "GG.1503:2", 1, 0),
                     ("definition", "GG.1503:def:Terminally Ill", 0, 1)]
    assert m.execute("SELECT reed_verdict FROM questionnaire_questions WHERE n = 2").fetchone() == (None,)

    # saving what is already there changes nothing and journals nothing
    before = len(journal(m))
    gu._write(qa.QDIR / QID / "answers.json", [ANSWER])
    gu._write(qa.QDIR / QID / "answers.json", [{k: v for k, v in ANSWER.items() if k != "answered_at"}])
    assert len(journal(m)) == before


def test_reed_answering_again_is_journaled_with_the_answer_it_replaced(q):
    m = q
    before = len(journal(m))
    gu._write(qa.QDIR / QID / "answers.json", [{**ANSWER, "verdict": "covered", "answer": "Yes",
                                               "answered_at": "2026-12-12 10:00:00"}])
    rows = journal(m)[before:]
    assert [(b, i, a) for b, i, a, _ in rows] == [("reed", "Q1", "answer changed")]
    assert rows[0][3]["was"]["reed_verdict"] == "partial"
    assert A.load(m, "questionnaire", QID, "answers")[0]["verdict"] == "covered"
    # taking the answer away empties its columns and its rows
    gu._write(qa.QDIR / QID / "answers.json", [])
    assert m.execute("SELECT reed_verdict, rounds FROM questionnaire_questions WHERE n = 1").fetchone() == (None, None)
    assert m.execute("SELECT count(*) FROM answer_parts").fetchone()[0] == 0
    assert m.execute("SELECT count(*) FROM answer_reads").fetchone()[0] == 0


def test_alex_deciding_fills_her_columns_and_writes_one_journal_row(q):
    m = q
    before = len(journal(m))
    dec = qa.decide(QID, 1, "change", "covered", ["GG.1503:0", "GG.9999:1"], "the prognosis is in the glossary")
    assert dec["verdict"] == "covered" and dec["citations"] == ["GG.1503:0"]    # only clauses Reed read
    row = m.execute("""SELECT alex_action, alex_verdict, alex_answer, reed_verdict_seen, alex_cited,
                              cardinality(alex_clause_ids), alex_notes, reviewed_by
                         FROM questionnaire_questions WHERE n = 1""").fetchone()
    assert row == ("change", "covered", "Yes", "partial", ["GG.1503:0"], 1, "the prognosis is in the glossary", "alex")
    rows = journal(m)[before:]
    assert [(b, i, a) for b, i, a, _ in rows] == [("alex", "Q1", "change")]
    assert rows[0][3]["note"] == "the prognosis is in the glossary" and rows[0][3]["model_verdict"] == "partial"
    assert A.load(m, "questionnaire", QID, "review")["1"]["verdict"] == "covered"
    seen = gu.read_journal()
    assert [(e["questionnaire"], e["item"], e["action"]) for e in seen] == [(QID, "Q1", "change")]

    qa.decide(QID, 1, "undo", None, None, "")
    assert m.execute("SELECT alex_action, alex_verdict, reviewed_at FROM questionnaire_questions "
                     "WHERE n = 1").fetchone() == (None, None, None)
    assert [e["action"] for e in gu.read_journal()] == ["change", "undo"]
    with pytest.raises(KeyError):
        qa.decide(QID, 2, "accept", None, None, "")                 # no answer to accept yet


def test_uses_finds_the_questions_whose_answers_read_or_cite_a_policy(q):
    u = pa.uses("GG.1503")
    assert u["count"] == 1
    assert [(x["id"], [i["n"] for i in x["items"]]) for x in u["questionnaires"]] == [(QID, [1])]
    assert pa.uses("GG.1355")["count"] == 0


def test_the_list_and_my_questions_come_from_the_database(q):
    assert [(x["id"], x["questions"], x["answered"], x["approved"]) for x in qa.list_all()] == [(QID, 2, 1, 0)]
    added = qa.add_question("Is room and board paid for hospice members?")
    assert added["n"] == 1
    assert qa.add_question("Can the member revoke the election?")["n"] == 2
    assert {x["id"]: x["questions"] for x in qa.list_all()} == {QID: 2, qa.MINE_ID: 2}
    assert A.load(q, "questionnaire", qa.MINE_ID, "meta")["source_fmt"] == "Question from Alex Q{n}"
    with pytest.raises(KeyError):
        qa.qdir("not-there")


def test_the_import_brings_the_files_history_and_writes_no_journal_rows(app):
    m = app[0]
    with pa._own("main") as c:
        for name, data in (("meta", META), ("questions", QUESTIONS), ("answers", [ANSWER]),
                           ("review", {"1": {"action": "accept", "verdict": "partial", "answer": "No",
                                             "model_verdict": "partial", "citations": ["GG.1503:0"], "note": "",
                                             "t": "2026-12-11 11:00"}})):
            A.save(c, "questionnaire", QID, name, data, "alex", imported_from=ZoneInfo("America/Chicago"))
    assert journal(m) == []
    # the files' times are read in the zone they were written in
    assert m.execute("SELECT answered_at = '2026-12-11 10:00:00-06' FROM questionnaire_questions "
                     "WHERE n = 1").fetchone() == (True,)
    assert m.execute("SELECT alex_action, reviewed_by FROM questionnaire_questions WHERE n = 1").fetchone() == (
        "accept", "alex")
    assert m.execute("SELECT current_setting('readily.quiet', true)").fetchone()[0] in (None, "", "off")


GUIDE = Path(__file__).resolve().parent.parent / "data" / "app" / "guides" / "ecm-2026-01"


def test_a_guide_and_alex_deciding_on_a_rule(app):
    import json
    m = app[0]
    recs = {n: json.loads((GUIDE / f"{n}.json").read_text(encoding="utf-8"))
            for n in ("meta", "structure", "parts", "rulings", "rules", "checks")}
    gu._write_all(gu.GUIDES / "ecm-2026-01", recs)
    assert [g["id"] for g in gu.list_guides()] == ["ecm-2026-01"]
    for name in ("parts", "rulings", "rules"):
        assert A.load(m, "guide", "ecm-2026-01", name) == recs[name], name
    checks = A.load(m, "guide", "ecm-2026-01", "checks")
    assert checks.keys() == recs["checks"].keys()
    assert m.execute("SELECT count(*) FROM guide_rules WHERE reed_status IS NOT NULL").fetchone()[0] == len(checks)

    rid, c = next(iter(checks.items()))
    other = next(v for v in ("covered", "partial", "not_covered") if v != c["verdict"])
    before = len(journal(m))
    gu.decide("ecm-2026-01", rid, "change", other, "the referral time is in GG.1355")
    row = m.execute("SELECT alex_action, alex_status, reed_status_seen, alex_notes, reviewed_by FROM guide_rules "
                    "WHERE key = %s", [rid]).fetchone()
    assert row == ("change", A.GUIDE_STATUS[other], A.GUIDE_STATUS[c["verdict"]],
                   "the referral time is in GG.1355", "alex")
    rows = journal(m)[before:]
    assert [(b, i, a) for b, i, a, _ in rows] == [("alex", rid, "change")]
    assert A.load(m, "guide", "ecm-2026-01", "decisions")[rid]["verdict"] == other
    gu.decide("ecm-2026-01", rid, "undo", None, "")
    assert m.execute("SELECT alex_action FROM guide_rules WHERE key = %s", [rid]).fetchone() == (None,)
    assert [e["action"] for e in gu.read_journal()] == ["change", "undo"]
