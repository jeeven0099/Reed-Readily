"""Uploading a questionnaire: bad files are refused with a plain reason and leave nothing behind.
Free and offline: the PDFs are made here, and nothing calls Reed."""
import sys
from pathlib import Path

import pymupdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "readily"))
import questionnaire_app as qa  # noqa: E402

GOOD = [
    "1. Does the P&P state that the plan covers hospice care for Members?",
    "(Reference: APL 25-008, page 2)", "Yes", "No", "Citation:",
    "2. Does the P&P state that the plan notifies the Member's provider within five days?",
    "(Reference: APL 25-008, page 3)", "Yes", "No", "Citation:",
    "3. Is there a P&P that describes how the plan pays hospice claims?",
    "(Reference: APL 25-008, page 4)", "Yes", "No", "Citation:",
]


def pdf(*pages: list[str], size: float = 11) -> bytes:
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page()
        for i, line in enumerate(lines):
            page.insert_text((72, 80 + 18 * i), line, fontsize=size)
    return doc.tobytes()


def apl(number: str | None, body: list[str]) -> bytes:
    head = [f"ALL PLAN LETTER {number}"] if number else ["MEMO TO STAFF"]
    return pdf(head + ["DATE: January 2, 2025", "SUBJECT: HOSPICE SERVICES"] + body, size=12)


@pytest.fixture(autouse=True)
def scratch(tmp_path, monkeypatch):
    monkeypatch.setattr(qa, "QDIR", tmp_path / "questionnaires")
    monkeypatch.setattr(qa, "STAGING", tmp_path / "staging")
    return tmp_path


def nothing_left(tmp: Path) -> bool:
    return not any((tmp / "questionnaires").glob("*")) and not any((tmp / "staging").glob("*"))


def refused(tmp, form: bytes, apl_pdf: bytes | None = None) -> str:
    with pytest.raises(ValueError) as e:
        qa.add_questionnaire(form, "Test upload", apl_pdf)
    assert nothing_left(tmp)
    msg = str(e.value)
    assert msg.startswith("I couldn't read “Test upload” as a questionnaire.")
    assert "Error" not in msg                     # no "ValueError:"-style prefixes for Alex
    return msg


def test_a_good_questionnaire_is_added(scratch):
    qid = qa.add_questionnaire(pdf(GOOD), "Test upload", None)
    m = qa.meta(qid)
    assert m["status"] == "ready" and m["questions"] == 3 and m["apl"] is None
    assert not any((scratch / "staging").glob("*"))


def test_not_a_questionnaire(scratch):
    msg = refused(scratch, pdf(["1. Does the plan cover it?", "1. Is it written?", "2. Are members told?"]))
    assert "do not run 1, 2, 3" in msg


def test_no_numbered_questions(scratch):
    assert "No numbered questions" in refused(scratch, pdf(["Hospice policy", "Some text about members."]))


def test_a_scan_or_blank_pdf(scratch):
    assert "no text" in refused(scratch, pdf([]))


def test_a_damaged_pdf(scratch):
    assert "could not be opened" in refused(scratch, b"%PDF-1.7\nnot really a pdf")


def test_a_question_starting_with_another_word_in_the_middle(scratch):
    lines = GOOD[:5] + ["2. Please describe how the plan notifies providers."] + GOOD[10:]
    msg = refused(scratch, pdf(lines))
    assert "Question 2 was not found" in msg and "Please describe" in msg


def test_a_last_question_starting_with_another_word(scratch):
    lines = GOOD + ["4. Please describe how the plan trains staff on hospice."]
    msg = refused(scratch, pdf(lines))
    assert "Question 3 seems to also hold question 4" in msg


def test_wrong_document_as_the_apl(scratch):
    msg = refused(scratch, pdf(GOOD), apl(None, ["Staff should read the hospice policy."]))
    assert "does not look like an All Plan Letter" in msg


def test_a_different_apl(scratch):
    msg = refused(scratch, pdf(GOOD), apl("24-012", ["Plans must cover hospice care."]))
    assert "cite APL 25-008" in msg and "APL 24-012" in msg


def test_the_right_apl_with_little_matching_text_is_added_with_a_warning(scratch):
    qid = qa.add_questionnaire(pdf(GOOD), "Test upload", apl("25-008", ["Unrelated text about pharmacy."]))
    m = qa.meta(qid)
    assert m["status"] == "ready" and m["apl"] == "APL 25-008"
    assert m["apl_note"] and "were matched to its text" in m["apl_note"]


def test_questions_that_cite_an_apl_uploaded_without_it_get_a_warning(scratch):
    qid = qa.add_questionnaire(pdf(GOOD), "Test upload", None)
    note = qa.meta(qid)["apl_note"]
    assert "cite APL 25-008, but no APL was added" in note and "upload the questionnaire again" in note


def test_a_questionnaire_uploaded_before_the_warning_still_shows_it(scratch):
    qid = qa.add_questionnaire(pdf(GOOD), "Test upload", None)
    f = qa.qdir(qid) / "meta.json"
    qa._write(f, {**qa.meta(qid), "apl_note": None})        # as Test_dummy was saved
    assert "no APL was added" in qa.view(qid)["meta"]["apl_note"]


def test_questions_citing_no_apl_get_no_warning():
    assert qa.missing_apl_note([{"n": 1, "text": "Is hospice covered?", "reference": "Contract, page 3"}]) is None
