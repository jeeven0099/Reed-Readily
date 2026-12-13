"""A small Word (.docx) writer: titles, headings, paragraphs and quotes, nothing more.

A .docx is a zip of a few XML files. Writing them directly keeps the app free of another
dependency for what is a plain, read-only export. Word, LibreOffice and Google Docs all open it.

    doc = [("title", "ECM Guide rules"), ("h1", "Section IV"), ("p", [("Rule: ", "b"), ("text", "")])]
    data = docx_bytes(doc)

Each block is (style, content). Content is a string or a list of (text, format) runs, where
format holds "b" for bold and/or "i" for italic. Styles: title, subtitle, h1, h2, p, quote, note.
"""
from __future__ import annotations

import io
import re
import zipfile
from xml.sax.saxutils import escape

STYLE_IDS = {"title": "Title", "subtitle": "Subtitle", "h1": "Heading1", "h2": "Heading2",
             "p": None, "quote": "Quote", "note": "Note"}

# characters XML 1.0 does not allow (PDF text sometimes carries them)
_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

_DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _style(sid: str, name: str, ppr: str, rpr: str, outline: int | None = None) -> str:
    ol = f'<w:outlineLvl w:val="{outline}"/>' if outline is not None else ""
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>'
            f'<w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>'
            f'<w:pPr>{ppr}{ol}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')


_STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles {_W}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>
<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault>
<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
{_style("Title", "Title", '<w:spacing w:after="80"/>', '<w:b/><w:sz w:val="40"/><w:color w:val="1A7F78"/>')}
{_style("Subtitle", "Subtitle", '<w:spacing w:after="240"/>', '<w:color w:val="595959"/>')}
{_style("Heading1", "heading 1", '<w:keepNext/><w:spacing w:before="360" w:after="80"/>',
        '<w:b/><w:sz w:val="30"/><w:color w:val="1A7F78"/>', 0)}
{_style("Heading2", "heading 2", '<w:keepNext/><w:spacing w:before="240" w:after="60"/>',
        '<w:b/><w:sz w:val="24"/>', 1)}
{_style("Quote", "Quote", '<w:ind w:left="567"/><w:pBdr><w:left w:val="single" w:sz="12" w:space="8" w:color="BFBFBF"/></w:pBdr>',
        '<w:i/><w:color w:val="404040"/>')}
{_style("Note", "Note", '<w:spacing w:after="80"/>', '<w:sz w:val="18"/><w:color w:val="7F7F7F"/>')}
</w:styles>"""


def _run(text: str, fmt: str = "") -> str:
    rpr = ("<w:b/>" if "b" in fmt else "") + ("<w:i/>" if "i" in fmt else "")
    rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
    lines = _BAD.sub("", text).split("\n")
    body = "<w:br/>".join(f'<w:t xml:space="preserve">{escape(x)}</w:t>' for x in lines)
    return f"<w:r>{rpr}{body}</w:r>"


def _para(style: str, content) -> str:
    if style not in STYLE_IDS:
        raise ValueError(f"unknown style {style!r}")
    sid = STYLE_IDS[style]
    ppr = f'<w:pPr><w:pStyle w:val="{sid}"/></w:pPr>' if sid else ""
    runs = [(content, "")] if isinstance(content, str) else content
    return f"<w:p>{ppr}{''.join(_run(t, f) for t, f in runs)}</w:p>"


def docx_bytes(blocks: list[tuple]) -> bytes:
    body = "".join(_para(s, c) for s, c in blocks)
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {_W}><w:body>{body}'
                '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
                '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/>'
                "</w:sectPr></w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _CONTENT_TYPES)
        z.writestr("_rels/.rels", _RELS)
        z.writestr("word/_rels/document.xml.rels", _DOC_RELS)
        z.writestr("word/styles.xml", _STYLES)
        z.writestr("word/document.xml", document)
    return buf.getvalue()
