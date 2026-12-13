"""The Word export of a Guide's rules: a valid .docx with each rule, its Guide sentences and pages."""
import io
import zipfile
from xml.dom import minidom

import pytest

import guide_update as gu
import word_doc


def unzip(data: bytes) -> dict[str, str]:
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n).decode("utf-8") for n in z.namelist()}


def test_docx_has_the_parts_word_needs_and_every_part_is_valid_xml():
    files = unzip(word_doc.docx_bytes([("title", "T"), ("p", "hello")]))
    assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/styles.xml",
            "word/_rels/document.xml.rels"} <= set(files)
    for text in files.values():
        minidom.parseString(text)


def test_text_is_escaped_and_bad_characters_dropped():
    doc = unzip(word_doc.docx_bytes([("p", [("A & B <c> \x0b\"q\"", "b")])]))["word/document.xml"]
    minidom.parseString(doc)
    assert "A &amp; B &lt;c&gt; " in doc and "\x0b" not in doc and "<w:b/>" in doc


def test_unknown_style_is_refused():
    with pytest.raises(ValueError):
        word_doc.docx_bytes([("h9", "x")])


def test_rules_docx_lists_each_rule_with_its_quote_and_page(monkeypatch):
    view = {"guide": {"title": "Test Guide"}, "parts": [{
        "key": "k", "title": "Section IV", "pages": [10, 11], "marker": "Updated January 2026", "rules": [
            {"id": "IV.1", "tier": "gap", "strength": "must", "question": "Does the P&P say X?",
             "source_text": [{"id": "p10.s02", "text": "Plans must do X.", "page": 10}], "review_flags": []},
            {"id": "IV.2", "tier": "recommended", "strength": "should", "question": "Does it say Y?",
             "origin": "added by Alex", "source_text": [], "review_flags": ["30 days"]},
        ]}]}
    monkeypatch.setattr(gu, "rules_view", lambda gid: view)
    doc = unzip(gu.rules_docx("any"))["word/document.xml"]
    for text in ("Test Guide: requirements", "2 rules from 1 part of", "1 mandatory, 1 recommended",
                 "Section IV", "pages 10-11 · Updated January 2026 · 2 rules",
                 "IV.1 · Mandatory · must", "Does the P&amp;P say X?", "p. 10", "“Plans must do X.”",
                 "IV.2 · Recommended · should · added by Alex", "Check this rule: 30 days",
                 "No Guide sentence is linked to this rule."):
        assert text in doc, text
