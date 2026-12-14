"""The Policies tab on Postgres (policies_app with DATABASE_URL set): it browses the library in the
main database, its change list is the main journal, and adding, replacing or retiring a P&P saves it
in main and brings the vector database up to date, so the next search ranks the new clauses.

Needs READILY_TEST_DSN (a disposable Postgres with pgvector), like test_search_db.py, whose scratch
schemas and stand-in embedder it uses. Skipped when the variable is unset.
"""
import contextlib
import time
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guide_update as gu  # noqa: E402
import policies_app as pa  # noqa: E402
import policy_ingest as P  # noqa: E402
import search_db as S  # noqa: E402
import test_search_db  # noqa: E402
from test_search_db import DSN, library  # noqa: E402
from test_search_pg import pg_searcher  # noqa: E402

pytestmark = pytest.mark.skipif(not DSN, reason="READILY_TEST_DSN is not set")
dbs = test_search_db.dbs      # the scratch main (and search) schemas
GG1503 = Path(__file__).resolve().parent / "fixtures" / "GG.1503_CEO20240924_v20240901.pdf"


def quiet(**_):
    pass


@pytest.fixture
def app(dbs, monkeypatch, tmp_path):
    """policies_app on the scratch schemas: its searcher, its connections and its folders."""
    import psycopg
    m, s = dbs
    library(m)
    paths = {"main": m.execute("SHOW search_path").fetchone()[0], "search": s.execute("SHOW search_path").fetchone()[0]}

    @contextlib.contextmanager
    def own(name):
        with psycopg.connect(DSN, autocommit=True) as c:
            c.execute(f"SET search_path TO {paths[name]}")
            yield c

    monkeypatch.setenv("DATABASE_URL", DSN)
    monkeypatch.setattr(pa, "_STORES", {"main": m, "search": s})
    monkeypatch.setattr(pa, "_SEARCHER", pg_searcher(m, s))
    monkeypatch.setattr(pa, "_CACHE", {})
    monkeypatch.setattr(pa, "_own", own)
    monkeypatch.setattr(pa, "STAGE", tmp_path / "staging")
    monkeypatch.setattr(pa, "LIB_PDF", tmp_path / "pdfs")
    monkeypatch.setattr(gu, "DATA", tmp_path)
    monkeypatch.setattr(gu, "GUIDES", tmp_path / "guides")
    monkeypatch.setattr(gu, "JOURNAL", tmp_path / "journal.jsonl")
    return m, s


def test_the_tab_browses_the_library_in_the_database(app):
    v = pa.list_view()
    assert [r["policy"] for r in v["policies"]] == ["GG.1355", "GG.1503"]
    assert v["counts"] == {"policies": 2, "clauses": 7, "folders": 1}
    assert v["index_built"] and v["changes"] == []
    p = pa.policy_view("GG.1503")
    assert [c["text"] for c in p["clauses"]][0] == "Hospice care is covered for a terminally ill member"
    assert {d["term"] for d in p["definitions"]} == {"Terminally Ill", "Hospice Care"}
    assert p["has_pdf"] is False and pa.PID.match("GG.1503")


def test_replacing_a_policy_saves_it_in_main_and_updates_the_vector_database(app):
    m, s = app
    r = pa.preview(GG1503.read_bytes(), GG1503.name)
    assert r["action"] == "replace" and r["current"]["clauses"] == 4 and r["clauses"] > 4
    assert pa.policies()["GG.1503"]["title"] == "Hospice services"     # a preview changes nothing

    done = pa.apply(r["token"], "new revision", quiet)
    assert done["action"] == "replaced" and done["version"] == 2
    assert done["index"]["clauses"] == 3 + r["clauses"]
    assert S.check(m, s) == []                                          # the vector database has it
    assert m.execute("SELECT count(*) FROM outbox WHERE done_at IS NULL").fetchone()[0] == 0
    assert pa.policies()["GG.1503"]["title"] != "Hospice services"
    hits = pa.searcher().search("hospice election revocation", k=3)
    assert hits and all(h["score"] > 0 for h in hits)

    ch = pa.changes()
    assert [(c["policy"], c["action"], c["note"]) for c in ch] == [("GG.1503", "replaced", "new revision")]
    assert ch[0]["at"] <= done["at"]
    v = pa.policy_view("GG.1503")
    assert v["has_pdf"] and v["changes"][0]["action"] == "replaced"
    assert gu.read_journal()[0]["item"] == "GG.1503"


def test_the_file_already_current_is_refused_at_preview(app):
    r = pa.preview(GG1503.read_bytes(), GG1503.name)
    pa.apply(r["token"], "", quiet)
    with pytest.raises(P.Refused, match="already version 2"):
        pa.preview(GG1503.read_bytes(), GG1503.name)
    assert not any(pa.STAGE.iterdir())


def test_retiring_takes_it_out_of_main_and_the_vector_database(app):
    m, s = app
    done = pa.retire("GG.1355", "merged into GG.1503", quiet)
    assert done["action"] == "retired" and done["index"] == {"clauses": 4, "policies": 1}
    assert list(pa.policies()) == ["GG.1503"]
    assert S.check(m, s) == []
    assert all(h["policy"] == "GG.1503" for h in pa.searcher().search("enhanced care management", k=5))
    assert pa.changes()[-1]["action"] == "retired"


# ---------------------------------------------------------------- the worker
def test_a_failed_update_is_saved_and_the_worker_applies_it_later(app, monkeypatch):
    m, s = app
    r = pa.preview(GG1503.read_bytes(), GG1503.name)
    real = S.refresh

    def down(*a, **k):
        raise OSError("the vector database is not answering")
    monkeypatch.setattr(S, "refresh", down)
    done = pa.apply(r["token"], "new revision", quiet)
    assert done["version"] == 2 and "Reed retries it in the background" in done["notice"]
    assert pa.policies()["GG.1503"]["title"] != "Hospice services"      # saved in main
    w = pa.list_view()["index_waiting"]
    assert w["pending"] == 1 and "not answering" in w["error"]
    assert S.check(m, s)                                                # the vector database is behind
    with pytest.raises(OSError):
        pa.index_once()
    assert pa.index_waiting()["pending"] == 1

    monkeypatch.setattr(S, "refresh", real)
    assert pa.index_once() == 1
    assert S.check(m, s) == [] and pa.index_waiting() == {"pending": 0, "error": None}
    assert pa.index_once() == 0                                         # nothing waits: no work, no model


def test_the_worker_thread_applies_what_another_process_saved(app):
    m, s = app
    with pa._own("main") as c:                                          # as the command line would
        P.retire(c, "GG.1355", by="alex", note="merged")
    assert pa.index_waiting()["pending"] == 1
    pa.start_worker(every=0.2)
    try:
        give_up = time.monotonic() + 60
        while pa.index_waiting()["pending"] and time.monotonic() < give_up:
            time.sleep(0.2)
    finally:
        pa.stop_worker()
    assert pa.index_waiting()["pending"] == 0 and S.check(m, s) == []
    assert pa._WORKER is None
