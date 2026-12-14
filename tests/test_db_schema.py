"""The main database schema (db/main) and its migration runner (readily/db.py).

Needs a disposable Postgres: set READILY_TEST_DSN (never the live database). Each test builds
the schema in a scratch schema of its own and drops it afterwards. Skipped when the variable is unset.
"""
import hashlib
import os
import shutil
import sys
import threading
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import db  # noqa: E402

DSN = os.environ.get("READILY_TEST_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
MAIN = db.STORES["main"].folder

if DSN:
    import psycopg
    from psycopg import errors


@pytest.fixture
def conn():
    with psycopg.connect(DSN, autocommit=True) as c:
        yield c


@pytest.fixture
def schema(conn):
    """A fresh schema name; dropped with everything in it after the test."""
    name = f"t_{uuid.uuid4().hex[:10]}"
    yield name
    conn.execute(f"DROP SCHEMA IF EXISTS {name} CASCADE")


@pytest.fixture
def s(conn, schema):
    """The main schema applied in a scratch schema; returns a function running SQL there."""
    db.migrate(conn, MAIN, schema)
    conn.execute(f"SET search_path TO {schema}, public")

    def run(sql, params=None):
        return conn.execute(sql, params)
    return run


def policy(s, code="GG.1503", version=1, status="current"):
    return s("""INSERT INTO policies (code, version, status, folder, title, applies_found, in_scope, pages,
                                      file_name, added_by)
                VALUES (%s, %s, %s, 'GG', 't', true, true, 3, 'f.pdf', 'alex') RETURNING id""",
             [code, version, status]).fetchone()[0]


def clause(s, policy_id, label="II.D", code="GG.1503", text="t"):
    return s("""INSERT INTO policy_clauses (policy_id, piece_id, ord, label, section, kind, text, context_text,
                                            page_start, page_end, words, embed_sha)
                VALUES (%s, %s, (SELECT count(*) FROM policy_clauses WHERE policy_id = %s), %s, 'POLICY',
                        'clause', %s, %s, 1, 1, 1, 'x') RETURNING id""",
             [policy_id, f"{code}:{label}", policy_id, label, text, f"POLICY > {label}: {text}"]).fetchone()[0]


def entry(s, policy_id, term="Hospice", definition="x"):
    return s("""INSERT INTO policy_glossary (policy_id, ord, term, definition, page_start, page_end)
                VALUES (%s, (SELECT count(*) FROM policy_glossary WHERE policy_id = %s), %s, %s, 15, 15)
                RETURNING id""", [policy_id, policy_id, term, definition]).fetchone()[0]


def questionnaire(s, code="dhcs-hospice", version=1, status="current"):
    return s("""INSERT INTO questionnaires (code, version, status, title, added_by)
                VALUES (%s, %s, %s, 't', 'import') RETURNING id""", [code, version, status]).fetchone()[0]


def question(s, qn_id, n=1, **cols):
    names = ", ".join(["questionnaire_id", "n", "text", *cols])
    marks = ", ".join(["%s"] * (3 + len(cols)))
    return s(f"INSERT INTO questionnaire_questions ({names}) VALUES ({marks}) RETURNING id",
             [qn_id, n, "Does the P&P state ...?", *cols.values()]).fetchone()[0]


def guide(s, code="ecm-2026-01", version=1, status="current"):
    return s("""INSERT INTO guides (code, version, status, title, added_by)
                VALUES (%s, %s, %s, 't', 'import') RETURNING id""", [code, version, status]).fetchone()[0]


def rule(s, guide_id, key="VIII.referrals.A3", ord=1, **cols):
    names = ", ".join(["guide_id", "key", "ord", "section", "obligation", "source_text", *cols])
    marks = ", ".join(["%s"] * (6 + len(cols)))
    return s(f"INSERT INTO guide_rules ({names}) VALUES ({marks}) RETURNING id",
             [guide_id, key, ord, "VIII.referrals", "MCPs must ...", "MCPs must ...", *cols.values()]).fetchone()[0]


ANSWERED = {"reed_answer": "No", "reed_verdict": "not_covered", "reed_explanation": "x",
            "answered_at": "2026-12-11 19:00+00", "model": "sonnet-5-5"}
CHECKED = {"reed_status": "in_policy", "reed_explanation": "x", "checked_at": "2026-12-12 00:03+00",
           "model": "sonnet-5-5"}


# ---------------------------------------------------------------- the runner

def test_applies_once_then_up_to_date(conn, schema):
    assert db.migrate(conn, MAIN, schema) == ["0001_policies.sql", "0002_documents.sql", "0003_spend.sql",
                                              "0004_rechecks.sql", "0005_answers.sql"]
    assert db.migrate(conn, MAIN, schema) == []
    assert set(db.applied(conn, schema)) == {1, 2, 3, 4, 5}


def test_the_policy_library_can_be_set_up_alone(conn, schema):
    # Supabase holds the policy library first; guides and questionnaires follow in 0002
    assert db.migrate(conn, MAIN, schema, upto=1) == ["0001_policies.sql"]
    assert db.migrate(conn, MAIN, schema, upto=1) == []
    has = lambda t: conn.execute("SELECT to_regclass(%s)", [f"{schema}.{t}"]).fetchone()[0] is not None  # noqa: E731
    assert all(has(t) for t in ("policies", "policy_clauses", "policy_glossary", "embeddings", "journal", "outbox"))
    assert not any(has(t) for t in ("documents", "questionnaires", "guides", "guide_rules", "llm_calls"))
    # the rest goes on later, and a journal entry can then name a document only if it exists
    assert db.migrate(conn, MAIN, schema) == ["0002_documents.sql", "0003_spend.sql", "0004_rechecks.sql",
                                              "0005_answers.sql"]
    conn.execute(f"SET search_path TO {schema}, public")
    with pytest.raises(errors.ForeignKeyViolation):
        conn.execute("INSERT INTO journal (by, tab, guide_id, action) VALUES ('alex', 'guide', 999, 'edit rule')")
    with pytest.raises(errors.ForeignKeyViolation):
        conn.execute("INSERT INTO journal (by, tab, document_id, action) VALUES ('alex', 'documents', 999, 'add')")
    with pytest.raises(db.MigrationError, match="no migration 0009"):
        db.migrate(conn, MAIN, schema, upto=9)


def test_remote_databases_are_reached_over_tls_only():
    o = db.connect_options
    assert o("postgresql://u:p@aws-0-us-west-1.pooler.supabase.com:6543/postgres") == {
        "prepare_threshold": None, "sslmode": "require"}
    assert o("host=db.example.supabase.co sslmode=disable")["sslmode"] == "require"
    assert "sslmode" not in o("host=db.example.supabase.co sslmode=verify-full")   # stricter is kept
    assert "sslmode" not in o("host=127.0.0.1 port=54329 user=bench dbname=readily_dev")
    assert "sslmode" not in o("host=/var/run/postgresql dbname=x")
    assert "sslmode" not in o("dbname=x")


def test_edited_migration_is_refused(conn, schema, tmp_path):
    folder = tmp_path / "m"
    shutil.copytree(MAIN, folder)
    db.migrate(conn, folder, schema)
    f = folder / "0001_policies.sql"
    f.write_text(f.read_text(encoding="utf-8") + "\n-- edited\n", encoding="utf-8")
    with pytest.raises(db.MigrationError, match="changed after it was applied"):
        db.migrate(conn, folder, schema)


def test_missing_migration_is_refused(conn, schema, tmp_path):
    folder = tmp_path / "m"
    folder.mkdir()
    (folder / "0001_a.sql").write_text("CREATE TABLE a (x int);")
    db.migrate(conn, folder, schema)
    (folder / "0001_a.sql").unlink()
    with pytest.raises(db.MigrationError, match="file is missing"):
        db.migrate(conn, folder, schema)


def test_a_failing_migration_applies_nothing(conn, schema, tmp_path):
    folder = tmp_path / "m"
    folder.mkdir()
    (folder / "0001_a.sql").write_text("CREATE TABLE a (x int);")
    (folder / "0002_b.sql").write_text("CREATE TABLE b (x no_such_type);")
    with pytest.raises(psycopg.Error):
        db.migrate(conn, folder, schema)
    assert conn.execute("SELECT to_regclass(%s)", [f"{schema}.a"]).fetchone()[0] is None
    assert db.applied(conn, schema) == {}


def test_numbering_gaps_and_stray_names_are_refused(tmp_path):
    (tmp_path / "0001_a.sql").write_text("")
    (tmp_path / "0003_c.sql").write_text("")
    with pytest.raises(db.MigrationError, match="without gaps"):
        db.migration_files(tmp_path)
    (tmp_path / "0003_c.sql").unlink()
    (tmp_path / "2_Bad.sql").write_text("")
    with pytest.raises(db.MigrationError, match="named"):
        db.migration_files(tmp_path)


def test_two_instances_starting_together_apply_it_once(schema):
    results, failures = [], []

    def start():
        try:
            with psycopg.connect(DSN, autocommit=True) as c:
                results.append(db.migrate(c, MAIN, schema))
        except Exception as e:   # noqa: BLE001  reported below
            failures.append(e)

    threads = [threading.Thread(target=start) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not failures
    assert sorted(results) == [[], ["0001_policies.sql", "0002_documents.sql", "0003_spend.sql", "0004_rechecks.sql",
                                    "0005_answers.sql"]]


# ---------------------------------------------------------------- the schema's rules

@pytest.mark.parametrize("add", [
    lambda s, v, st: s("""INSERT INTO documents (kind, code, version, status, title, added_by)
                          VALUES ('APL', 'APL 25-008', %s, %s, 't', 'import')""", [v, st]),
    lambda s, v, st: questionnaire(s, version=v, status=st),
    lambda s, v, st: guide(s, version=v, status=st),
])
def test_one_current_version_per_code_and_old_ones_kept(s, add):
    add(s, 1, "current")
    with pytest.raises(errors.UniqueViolation):
        add(s, 2, "current")
    with pytest.raises(errors.UniqueViolation):
        add(s, 1, "superseded")                           # one row per version
    with pytest.raises(errors.CheckViolation):
        add(s, 2, "draft")
    add(s, 2, "superseded")


def test_policies_have_their_own_table(s):
    with pytest.raises(errors.CheckViolation):
        policy(s, code="not a code")
    policy(s, code="AA.1207a")
    v1 = policy(s, code="GG.1503")
    with pytest.raises(errors.UniqueViolation):
        policy(s, code="GG.1503", version=2)               # one current row per policy
    with pytest.raises(errors.UniqueViolation):
        policy(s, code="GG.1503", version=1, status="superseded")   # one row per version
    s("UPDATE policies SET status = 'superseded' WHERE id = %s", [v1])
    policy(s, code="GG.1503", version=2)


def test_a_glossary_entry_belongs_to_a_policy_row(s):
    with pytest.raises(errors.ForeignKeyViolation):
        s("""INSERT INTO policy_glossary (policy_id, ord, term, definition, page_start, page_end)
             VALUES (999, 0, 'Hospice', 'care', 1, 1)""")
    p = policy(s)
    g = s("""INSERT INTO policy_glossary (policy_id, ord, term, definition, page_start, page_end)
             VALUES (%s, 0, 'Hospice', 'end of life care', 15, 16) RETURNING embed_sha""", [p]).fetchone()[0]
    assert g == hashlib.sha256("Hospice: end of life care".encode()).hexdigest()
    with pytest.raises(errors.CheckViolation):
        s("""INSERT INTO policy_glossary (policy_id, ord, term, definition, page_start, page_end)
             VALUES (%s, 1, 'Member', 'x', 5, 4)""", [p])


def test_embedding_key_is_the_texts_sha256(s):
    text = "CalOptima Health shall… Médi-Cal"
    s("INSERT INTO embeddings (model, text, vec) VALUES ('m', %s, %s)", [text, [0.25, -1.5]])
    sha, vec = s("SELECT text_sha, vec FROM embeddings").fetchone()
    assert sha == hashlib.sha256(text.encode("utf-8")).hexdigest()
    assert vec == [0.25, -1.5]
    with pytest.raises(errors.UniqueViolation):
        s("INSERT INTO embeddings (model, text, vec) VALUES ('m', %s, %s)", [text, [1.0]])


def test_answers_take_only_their_values(s):
    qn = questionnaire(s)
    for bad in ({**ANSWERED, "reed_answer": "Maybe"}, {**ANSWERED, "reed_verdict": "in_policy"},
                {**ANSWERED, "answered_at": None},                       # a verdict says when it was given
                {"alex_answer": "Yes", "reviewed_at": "2026-12-12 10:00+00"}):   # ... and a review by whom
        with pytest.raises(errors.CheckViolation):
            question(s, qn, **bad)
    question(s, qn, n=1, **ANSWERED)
    with pytest.raises(errors.UniqueViolation):
        question(s, qn, n=1)
    g = guide(s)
    for bad in ({**CHECKED, "reed_status": "covered"}, {**CHECKED, "checked_at": None},
                {"alex_status": "partly", "reviewed_by": "alex"}):
        with pytest.raises(errors.CheckViolation):
            rule(s, g, **bad)
    rule(s, g, **CHECKED, alex_action="change", alex_status="partly", alex_notes="see GG.1355", reviewed_by="alex",
         reviewed_at="2026-12-12 10:00+00")


def test_cited_clauses_definitions_and_passages_must_exist(s):
    p = policy(s)
    cl, g_ = clause(s, p), entry(s, p)
    qn, g = questionnaire(s), guide(s)
    with pytest.raises(errors.RaiseException, match="clause 999999 does not exist"):
        question(s, qn, **ANSWERED, clause_ids=[cl, 999999])
    with pytest.raises(errors.RaiseException, match="passage 999999 does not exist"):
        question(s, qn, passage_ids=[999999])
    with pytest.raises(errors.RaiseException, match="clause 999999 does not exist"):
        rule(s, g, **CHECKED, clause_ids=[999999])
    with pytest.raises(errors.RaiseException, match="glossary entry 999999 does not exist"):
        question(s, qn, **ANSWERED, glossary_ids=[999999])
    with pytest.raises(errors.RaiseException, match="glossary entry 999999 does not exist"):
        rule(s, g, **CHECKED, glossary_ids=[g_, 999999])
    q = question(s, qn, **ANSWERED, clause_ids=[cl], glossary_ids=[g_])
    r = rule(s, g, **CHECKED, clause_ids=[cl], glossary_ids=[g_])
    with pytest.raises(errors.RaiseException, match="does not exist"):
        s("UPDATE questionnaire_questions SET clause_ids = clause_ids || 999999::bigint WHERE id = %s", [q])
    with pytest.raises(errors.RaiseException, match="does not exist"):
        s("UPDATE guide_rules SET clause_ids = '{999999}' WHERE id = %s", [r])
    with pytest.raises(errors.RaiseException, match="does not exist"):
        s("UPDATE guide_rules SET glossary_ids = '{999999}' WHERE id = %s", [r])


def test_a_policy_gone_without_a_new_version_flags_the_answers_that_cite_it(s):
    old, other, third = policy(s), policy(s, code="GG.1355"), policy(s, code="AA.1000")
    c_old, c_other = clause(s, old), clause(s, other, code="GG.1355", label="II.Q")
    d_third = entry(s, third, "Terminally Ill")
    qn, g = questionnaire(s), guide(s)
    q1 = question(s, qn, n=1, **ANSWERED, clause_ids=[c_old])
    q2 = question(s, qn, n=2, **ANSWERED, clause_ids=[c_other])
    q3 = question(s, qn, n=3, **ANSWERED, glossary_ids=[d_third])   # cites only a definition
    r1 = rule(s, g, **CHECKED, clause_ids=[c_other, c_old])
    s("UPDATE policies SET title = 'renamed' WHERE id = %s", [old])          # not a status change
    flagged = lambda: (  # noqa: E731
        s("SELECT array_agg(id ORDER BY id) FROM questionnaire_questions WHERE needs_recheck").fetchone()[0],
        s("SELECT array_agg(id ORDER BY id) FROM guide_rules WHERE needs_recheck").fetchone()[0])
    assert flagged() == (None, None)
    s("UPDATE policies SET status = 'superseded' WHERE id = %s", [old])   # committed with no version 2
    policy(s, version=2)
    assert flagged() == ([q1], [r1])
    s("UPDATE policies SET status = 'retired' WHERE id = %s", [other])
    assert flagged() == ([q1, q2], [r1])
    s("UPDATE policies SET status = 'superseded' WHERE id = %s", [third])
    assert flagged() == ([q1, q2, q3], [r1])
    assert s("SELECT count(*) FROM journal").fetchone()[0] == 0              # a flag is not an answer change


def replace(s, conn, old, code="GG.1503", clauses=(), entries=()):
    """Version 2 of a policy, as an upload makes it: in one transaction, the old row superseded and
    the new one inserted with its clauses (label, text) and definitions (term, definition)."""
    with conn.transaction():
        s("SET LOCAL readily.by = 'alex'")
        s("UPDATE policies SET status = 'superseded' WHERE id = %s", [old])
        new = policy(s, code=code, version=2)
        ids = [clause(s, new, label, code, text) for label, text in clauses]
        gids = [entry(s, new, term, d) for term, d in entries]
    return new, ids, gids


def test_a_new_version_moves_unchanged_citations_and_flags_changed_ones(s, conn):
    old = policy(s)
    a, b, c = clause(s, old, "II.A", text="Hospice is covered."), clause(s, old, "II.B", text="Notify in 5 days."), \
        clause(s, old, "II.C", text="Gone in v2.")
    d1, d2 = entry(s, old, "Hospice", "end of life care"), entry(s, old, "Terminally Ill", "six months")
    qn, g = questionnaire(s), guide(s)
    q_same = question(s, qn, n=1, **ANSWERED, clause_ids=[a], glossary_ids=[d1])     # all unchanged
    q_reworded = question(s, qn, n=2, **ANSWERED, clause_ids=[a, b])                  # II.B reworded
    q_gone = question(s, qn, n=3, **ANSWERED, clause_ids=[c])                         # II.C removed
    q_def = question(s, qn, n=4, **ANSWERED, glossary_ids=[d2])                       # definition changed
    r_same = rule(s, g, **CHECKED, clause_ids=[a])
    new, (na, nb), (nd1, nd2) = replace(
        s, conn, old,
        clauses=[("II.A", "Hospice  is\ncovered."),          # whitespace only: unchanged
                 ("II.B", "Notify in 3 days.")],
        entries=[("hospice", "end of life care"), ("Terminally Ill", "twelve months")])
    rows = {r[0]: r[1:] for r in s("SELECT id, clause_ids, glossary_ids, needs_recheck FROM questionnaire_questions")}
    assert rows[q_same] == ([na], [nd1], False)
    assert rows[q_reworded] == ([na, b], [], True)        # the changed clause still names what Reed read
    assert rows[q_gone] == ([c], [], True)
    assert rows[q_def] == ([], [d2], True)
    assert s("SELECT clause_ids, needs_recheck FROM guide_rules WHERE id = %s", [r_same]).fetchone() == ([na], False)
    j = s("SELECT by, item, action, detail FROM journal ORDER BY id").fetchall()
    assert [(by, item, action) for by, item, action, _ in j] == [
        ("alex", "Q1", "citations moved"), ("alex", "Q2", "citations moved"), ("alex", "VIII.referrals.A3", "citations moved")]
    assert j[0][3]["policy"] == "GG.1503" and j[0][3]["was"]["clause_ids"] == [a]


def test_the_same_wording_uploaded_again_flags_nothing(s, conn):
    old = policy(s)
    a = clause(s, old, "II.A", text="Hospice is covered.")
    q = question(s, questionnaire(s), **ANSWERED, clause_ids=[a])
    new, (na,), _ = replace(s, conn, old, clauses=[("II.A", "Hospice is covered.")])
    assert s("SELECT clause_ids, needs_recheck FROM questionnaire_questions WHERE id = %s", [q]).fetchone() == ([na], False)
    # the plan an upload's preview reads gives the same answer before anything is stored
    assert s("SELECT tab, row_id, moves, flag FROM recheck_plan(%s, %s, %s, '{}', '{}')",
             [old, ["GG.1503:II.A"], ["POLICY > II.A: Hospice is covered."]]).fetchall() == []
    assert s("SELECT tab, row_id, moves, flag FROM recheck_plan(%s, %s, %s, '{}', '{}')",
             [new, ["GG.1503:II.A"], ["POLICY > II.A: Hospice is covered."]]).fetchall() == [("questionnaire", q, 1, False)]
    assert s("SELECT tab, row_id, moves, flag FROM recheck_plan(%s, '{}', '{}', '{}', '{}')",
             [new]).fetchall() == [("questionnaire", q, 0, True)]   # retiring it


def test_the_migration_puts_earlier_replacements_right(conn, schema):
    # before 0004 any replacement flagged every answer citing the old version
    db.migrate(conn, MAIN, schema, upto=3)
    conn.execute(f"SET search_path TO {schema}, public")
    s = lambda sql, p=None: conn.execute(sql, p)  # noqa: E731
    old = policy(s)
    a, b = clause(s, old, "II.A", text="same"), clause(s, old, "II.B", text="before")
    qn = questionnaire(s)
    q_same = question(s, qn, n=1, **ANSWERED, clause_ids=[a])
    q_changed = question(s, qn, n=2, **ANSWERED, clause_ids=[b])
    with conn.transaction():
        s("UPDATE policies SET status = 'superseded' WHERE id = %s", [old])
        new = policy(s, version=2)
        na, _ = clause(s, new, "II.A", text="same"), clause(s, new, "II.B", text="after")
    assert s("SELECT count(*) FROM questionnaire_questions WHERE needs_recheck").fetchone()[0] == 2
    assert db.migrate(conn, MAIN, schema, upto=4) == ["0004_rechecks.sql"]
    rows = dict((i, (c, f)) for i, c, f in s("SELECT id, clause_ids, needs_recheck FROM questionnaire_questions"))
    assert rows == {q_same: ([na], False), q_changed: ([b], True)}
    assert s("SELECT by, item, action FROM journal").fetchall() == [("migration 0004", "Q1", "citations moved")]


def test_every_change_to_an_answer_or_review_is_journaled(s, conn):
    qn, g = questionnaire(s), guide(s)
    q = question(s, qn, n=7, **ANSWERED)
    r = rule(s, g, **CHECKED)
    s("UPDATE questionnaire_questions SET needs_recheck = true, text = 'reworded' WHERE id = %s", [q])
    assert s("SELECT count(*) FROM journal").fetchone()[0] == 0              # neither is an answer
    with conn.transaction():
        s("SET LOCAL readily.by = 'alex'")
        s("""UPDATE questionnaire_questions SET alex_answer = 'Yes', alex_notes = 'GG.1503 covers it',
                    reviewed_at = now(), reviewed_by = 'alex', alex_action = 'change', alex_verdict = 'covered'
              WHERE id = %s""", [q])
    s("UPDATE guide_rules SET reed_status = 'partly', checked_at = now() WHERE id = %s", [r])
    rows = s("""SELECT by, tab, questionnaire_id, guide_id, item, action, detail FROM journal ORDER BY id""").fetchall()
    assert [r_[:6] for r_ in rows] == [
        ("alex", "questionnaire", qn, None, "Q7", "review changed"),
        (conn.info.user, "guide", None, g, "VIII.referrals.A3", "answer changed")]
    assert rows[0][6]["changed"] == ["alex_answer", "alex_notes", "reviewed_at", "reviewed_by", "alex_action",
                                     "alex_verdict"]
    assert rows[0][6]["was"]["alex_notes"] == "" and rows[0][6]["was"]["reed_verdict"] == "not_covered"
    assert rows[1][6]["changed"] == ["reed_status", "checked_at"]
    assert rows[1][6]["was"]["reed_status"] == "in_policy"


def test_the_journal_is_append_only(s):
    s("INSERT INTO journal (by, tab, action) VALUES ('alex', 'guide', 'accept')")
    with pytest.raises(errors.RaiseException, match="append-only"):
        s("UPDATE journal SET action = action")
    with pytest.raises(errors.RaiseException, match="append-only"):
        s("DELETE FROM journal")


def test_the_spend_record_is_append_only(s):
    s("""INSERT INTO llm_calls (step, model, input_tokens, output_tokens, cost_usd)
         VALUES ('verdict', 'sonnet-5-5', 10, 5, 0.01)""")
    with pytest.raises(errors.RaiseException, match="append-only"):
        s("UPDATE llm_calls SET cost_usd = 0")
    with pytest.raises(errors.RaiseException, match="append-only"):
        s("DELETE FROM llm_calls")
    with pytest.raises(errors.CheckViolation):
        s("""INSERT INTO llm_calls (step, model, input_tokens, output_tokens, cost_usd)
             VALUES ('verdict', 'sonnet-5-5', 10, 5, -1)""")


def test_saved_responses_are_kept_per_step(s):
    # the same request made for two steps keeps both answers: replaying a step gives back its own
    for step, verdict in (("eval.H6.2", "covered"), ("questionnaire.Q6.2", "partial")):
        s("""INSERT INTO llm_responses (step, cache_key, model, response) VALUES (%s, 'k1', 'sonnet-5-5', %s)""",
          [step, f'{{"parsed": {{"verdict": "{verdict}"}}}}'])
    assert s("""SELECT response->'parsed'->>'verdict' FROM llm_responses
                WHERE step = 'questionnaire.Q6.2' AND cache_key = 'k1'""").fetchone()[0] == "partial"
    with pytest.raises(errors.UniqueViolation):
        s("INSERT INTO llm_responses (step, cache_key, model, response) VALUES ('eval.H6.2', 'k1', 'm', '{}')")
    s("""INSERT INTO llm_calls (step, model, input_tokens, output_tokens, cost_usd, cache_key)
         VALUES ('questionnaire.Q6.2', 'sonnet-5-5', 1, 1, 0, 'k1')""")
    with pytest.raises(errors.ForeignKeyViolation):   # a call names a response saved for its own step
        s("""INSERT INTO llm_calls (step, model, input_tokens, output_tokens, cost_usd, cache_key)
             VALUES ('questionnaire.Q7', 'sonnet-5-5', 1, 1, 0, 'k1')""")
