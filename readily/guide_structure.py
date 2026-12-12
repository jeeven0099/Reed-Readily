"""Step 1: turn a DHCS Policy Guide PDF into a structured document.

Output is a flat list of nodes in reading order (headings, paragraphs, list items,
tables, footnotes), each carrying its heading path, pages, and sentences. Every
sentence has a stable id (``p101.s03``), its verbatim text, and per-line rectangles
on the page, so later steps can cite by id and the UI can highlight exact spans.

Layout rules are derived from the DHCS ECM Policy Guide (Segoe UI, single column):
  20pt bold = section, 16pt bold = subsection, 14pt bold = sub-subsection,
  12pt italic run-in label ending in ':' = paragraph heading,
  red bold-italic "(Updated <Month YYYY>)" = update marker,
  7-9pt digits = footnote markers, 11pt at page bottom = footnote text,
  '»' / '•' / 'N.' = list items, 12.5pt digits at the bottom = printed page number.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

import pymupdf

UPDATED_RE = re.compile(r"\((Updated|New|Revised)\s+[A-Z][a-z]+\s+\d{4}\)")
FIGURE_RE = re.compile(r"^(Figure|Table)\s+\d+", re.I)
RED_COLORS = {16711680, 12582912}  # update-marker reds seen in the Guide
BULLET_GLYPHS = {"»": 1, "•": 2, "▪": 2, "o": 3}
# "1." "2)" "a." "(1)" "(a)" "(iv)" "iv." list markers (only when indented past the margin)
LIST_NUM_RE = re.compile(r"^(\d{1,2}[.)]|[a-z][.)]|[ivx]{1,5}[.)]|\((\d{1,2}|[a-z]|[ivx]{1,5})\))$")


# ----------------------------------------------------------------------------- raw layer
@dataclass
class Char:
    c: str
    bbox: tuple  # x0, y0, x1, y1
    size: float
    font: str
    color: int


@dataclass
class VLine:
    """One visual line: all spans sharing a baseline on a page, left to right."""
    page: int  # 1-based PDF page index
    chars: list[Char]
    y0: float
    y1: float
    x0: float

    @property
    def text(self) -> str:
        return "".join(ch.c for ch in self.chars)


def _spans_to_chars(span) -> list[Char]:
    return [Char(ch["c"], tuple(ch["bbox"]), round(span["size"], 1), span["font"], span["color"])
            for ch in span["chars"]]


def read_vlines(page: pymupdf.Page) -> list[VLine]:
    raw = page.get_text("rawdict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)
    pieces = []  # (y0, y1, x0, chars)
    for b in raw["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b["lines"]:
            chars = [c for sp in ln["spans"] for c in _spans_to_chars(sp)]
            if not "".join(c.c for c in chars).strip():
                continue
            x0, y0, x1, y1 = ln["bbox"]
            pieces.append((y0, y1, x0, chars))
    # group pieces whose vertical centres are within 3pt into one visual line
    pieces.sort(key=lambda p: ((p[0] + p[1]) / 2, p[2]))
    vlines: list[VLine] = []
    for y0, y1, x0, chars in pieces:
        mid = (y0 + y1) / 2
        if vlines and abs(((vlines[-1].y0 + vlines[-1].y1) / 2) - mid) < 3.5:
            vl = vlines[-1]
            # insert a space between separate pieces on the same line
            merged = sorted([(vl.x0, vl.chars), (x0, chars)], key=lambda t: t[0])
            sep = Char(" ", (0, 0, 0, 0), 12.0, "", 0)
            vl.chars = merged[0][1] + [sep] + merged[1][1]
            vl.x0, vl.y0, vl.y1 = min(vl.x0, x0), min(vl.y0, y0), max(vl.y1, y1)
        else:
            vlines.append(VLine(page.number + 1, chars, y0, y1, x0))
    return vlines


# ----------------------------------------------------------------------------- doc model
@dataclass
class Sentence:
    id: str
    text: str
    page: int
    rects: list  # [[page, x0, y0, x1, y1], ...] one per line fragment
    links: list = field(default_factory=list)
    footnotes: list = field(default_factory=list)  # footnote numbers referenced


@dataclass
class Node:
    id: str
    type: str  # heading | paragraph | list_item | table | footnote | caption
    text: str
    level: int = 0  # heading level, or list depth
    heading_path: list = field(default_factory=list)
    updated: str | None = None  # e.g. "Updated January 2026" (inherited from headings)
    updated_marker: bool = False  # True when the marker is printed on this node itself
    pages: list = field(default_factory=list)
    sentences: list = field(default_factory=list)
    table: dict | None = None
    footnote_number: int | None = None
    label: str | None = None  # run-in heading like "Standard ECM Authorization Timeframes"
    number: str | None = None  # printed list number ("1.") for numbered list items


class _TextBuf:
    """Accumulates paragraph text with a parallel per-character geometry list."""

    def __init__(self):
        self.text: list[str] = []
        self.geo: list[tuple | None] = []  # (page, bbox) or None for synthetic chars
        self.fn_refs: list[tuple[int, int]] = []  # (char offset, footnote number)

    def add_line(self, page: int, chars: list[Char], fn_refs=()) -> int:
        """Append a line; ``fn_refs`` offsets are relative to ``chars``. Returns the start offset."""
        if self.text:
            prev = "".join(self.text).rstrip()
            if prev.endswith("-") and not prev.endswith(" -"):
                # keep compound hyphen, no space ("community-" + "based")
                while self.text and self.text[-1] == " ":
                    self.text.pop(); self.geo.pop()
            elif self.text[-1] != " ":
                self.text.append(" "); self.geo.append(None)
        start = len(self.text)
        for ch in chars:
            self.text.append(ch.c)
            self.geo.append((page, ch.bbox) if ch.bbox != (0, 0, 0, 0) else None)
        for off, n in fn_refs:
            self.fn_refs.append((start + off, n))
        return start

    @property
    def s(self) -> str:
        return "".join(self.text)


# ----------------------------------------------------------------------------- sentences
_ABBREV = r"(?:e\.g|i\.e|etc|vs|No|Nos|U\.S|Dr|Mr|Ms|Sec|Jan|Feb|Mar|Apr|Aug|Sept|Oct|Nov|Dec|approx|Inc|Co|St|al)"
_SPLIT_RE = re.compile(r"(?<!\b" + "e.g" + r")([.?!])([\"”’)]*)\s+(?=[\"“(]?[A-Z0-9])")


def split_sentences(text: str) -> list[tuple[int, int]]:
    """Return (start, end) char spans of sentences in ``text``."""
    spans, start = [], 0
    for m in _SPLIT_RE.finditer(text):
        end = m.end(2)
        head = text[start:m.start(1)]
        # don't split after a known abbreviation or a single initial / list number
        if re.search(r"\b" + _ABBREV + r"$", head) or re.search(r"(?:^|\s)[A-Z]$", head) \
                or re.search(r"(?:^|\s)\d{1,2}$", head.strip()[-3:] if len(head.strip()) <= 3 else ""):
            continue
        if text[start:end].strip():
            spans.append((start, end))
        start = m.end()
    if text[start:].strip():
        spans.append((start, len(text)))
    # trim whitespace
    out = []
    for a, b in spans:
        while a < b and text[a].isspace(): a += 1
        while b > a and text[b - 1].isspace(): b -= 1
        if b > a:
            out.append((a, b))
    return out


def _rects_for(geo, a, b):
    """Merge char boxes in [a, b) into one rect per (page, line)."""
    rects = []
    for g in geo[a:b]:
        if g is None:
            continue
        page, (x0, y0, x1, y1) = g
        if x1 <= x0 or y1 <= y0:  # zero-size glyphs (e.g. the tab after "VIII.")
            continue
        if rects and rects[-1][0] == page and abs(rects[-1][2] - y0) < 3:
            r = rects[-1]
            r[1], r[3], r[4] = min(r[1], x0), max(r[3], x1), max(r[4], y1)
        else:
            rects.append([page, x0, y0, x1, y1])
    return [[p, round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)] for p, x0, y0, x1, y1 in rects]


# ----------------------------------------------------------------------------- parser
class GuideParser:
    def __init__(self, pdf_path: str):
        self.doc = pymupdf.open(pdf_path)
        self.nodes: list[Node] = []
        self.heading_stack: list[tuple[int, str, str | None]] = []  # (level, text, updated)
        self.sent_counter: dict[int, int] = {}
        self.label_counter: dict[int, int] = {}
        self.footnotes: dict[int, Node] = {}
        self.printed_page: dict[int, str] = {}
        self._buf: _TextBuf | None = None
        self._buf_meta: dict | None = None
        self._links: dict[int, list] = {}

    # -- helpers
    def _path(self):
        return [h[1] for h in self.heading_stack]

    def _inherited_updated(self):
        for _, _, upd in reversed(self.heading_stack):
            if upd:
                return upd
        return None

    def _next_sid(self, page: int) -> str:
        self.sent_counter[page] = self.sent_counter.get(page, 0) + 1
        return f"p{page}.s{self.sent_counter[page]:02d}"

    def _links_for(self, rects):
        hits = []
        for page, x0, y0, x1, y1 in rects:
            for lk in self._links.get(page, []):
                r = lk["from"]
                if r.x0 < x1 and r.x1 > x0 and r.y0 < y1 and r.y1 > y0 and lk.get("uri"):
                    if lk["uri"] not in hits:
                        hits.append(lk["uri"])
        return hits

    def _flush(self):
        """Close the open paragraph / list item and split it into sentences."""
        buf, meta = self._buf, self._buf_meta
        self._buf = self._buf_meta = None
        if not buf or not buf.s.strip():
            if meta and meta.get("label") and meta.get("page"):
                self._push_label(meta["label"], meta.get("updated"), meta["page"])
            return
        text = buf.s
        node = Node(
            id=f"n{len(self.nodes) + 1:04d}", type=meta["type"], text=text.strip(),
            level=meta.get("level", 0), heading_path=self._path(),
            updated=meta.get("updated") or self._inherited_updated(), label=meta.get("label"),
            updated_marker=bool(meta.get("updated")), number=meta.get("number"),
        )
        pages = sorted({g[0] for g in buf.geo if g})
        node.pages = pages
        for a, b in split_sentences(text):
            first_page = next((g[0] for g in buf.geo[a:b] if g), pages[0] if pages else 0)
            rects = _rects_for(buf.geo, a, b)
            fns = [n for off, n in buf.fn_refs if a <= off <= b]
            node.sentences.append(asdict(Sentence(
                id=self._next_sid(first_page), text=text[a:b], page=first_page,
                rects=rects, links=self._links_for(rects), footnotes=fns)))
        self.nodes.append(node)

    def _open(self, type_, **meta):
        self._flush()
        self._buf = _TextBuf()
        self._buf_meta = {"type": type_, **meta}

    def _push_heading(self, level: int, text: str, updated: str | None, page: int, rects, footnotes=()):
        self._flush()
        while self.heading_stack and self.heading_stack[-1][0] >= level:
            self.heading_stack.pop()
        self.heading_stack.append((level, text, updated))
        self.nodes.append(Node(
            id=f"n{len(self.nodes) + 1:04d}", type="heading", text=text, level=level,
            heading_path=self._path(), updated=updated or self._inherited_updated(), pages=[page],
            updated_marker=bool(updated),
            sentences=[asdict(Sentence(self._next_sid(page), text, page, rects, footnotes=list(footnotes)))]))

    def _push_label(self, label: str, updated: str | None, page: int):
        """A run-in label alone on its line ("Provider Contracting:") with a list under it.

        Kept as a level-4 heading so the list items carry its name and any update marker
        printed beside it. Its sentence id uses its own counter (p16.L01) so the ids of the
        Guide's other sentences do not move."""
        label = label.lstrip(") ").strip()  # a bracket of the marker printed in the label colour
        while self.heading_stack and self.heading_stack[-1][0] >= 4:
            self.heading_stack.pop()
        self.heading_stack.append((4, label, updated))
        self.label_counter[page] = self.label_counter.get(page, 0) + 1
        self.nodes.append(Node(
            id=f"n{len(self.nodes) + 1:04d}", type="heading", text=label, level=4,
            heading_path=self._path(), updated=updated or self._inherited_updated(), pages=[page],
            updated_marker=bool(updated),
            sentences=[asdict(Sentence(f"p{page}.L{self.label_counter[page]:02d}", label, page, []))]))

    def _end_label_scope(self):
        while self.heading_stack and self.heading_stack[-1][0] >= 4:
            self.heading_stack.pop()

    # -- per line
    @staticmethod
    def _strip_fn_markers(chars: list[Char]):
        """Split out superscript footnote markers (small digits) from body chars."""
        body, refs, i = [], [], 0
        while i < len(chars):
            ch = chars[i]
            if ch.size <= 9.5 and ch.c.isdigit():
                j = i
                while j < len(chars) and chars[j].size <= 9.5 and chars[j].c.isdigit():
                    j += 1
                at = len(body)
                while at and not body[at - 1].c.strip():  # anchor "word 73" to the word
                    at -= 1
                refs.append((at, int("".join(c.c for c in chars[i:j]))))
                i = j
                continue
            body.append(ch); i += 1
        return body, refs

    def parse(self, first_page: int = 1, last_page: int | None = None):
        last_page = last_page or self.doc.page_count
        for pno in range(first_page - 1, last_page):
            page = self.doc[pno]
            self._links[pno + 1] = page.get_links()
            tables = [t for t in page.find_tables().tables]
            vlines = read_vlines(page)
            self._parse_page(pno + 1, vlines, tables)
        self._flush()
        return self

    def _parse_page(self, pno: int, vlines: list[VLine], tables):
        # footer page number
        body = []
        for vl in vlines:
            foot = [c for c in vl.chars if c.bbox[1] > 700 and c.bbox[0] > 500 and c.c.isdigit()
                    and c.size >= 10]
            if foot:
                self.printed_page[pno] = "".join(c.c for c in foot)
                vl.chars = [c for c in vl.chars if c not in foot]
                while vl.chars and not vl.chars[-1].c.strip(): vl.chars.pop()
            if vl.text.strip():
                body.append(vl)
        # footnote zone: starts at the first bottom-of-page line that begins with a small number
        fn_y = None
        for vl in body:
            first = next((c for c in vl.chars if c.c.strip()), None)
            if first and first.size <= 8 and first.c.isdigit() and vl.y0 > 450 and vl.x0 < 80:
                fn_y = vl.y0 if fn_y is None else min(fn_y, vl.y0)
        flow, fn_lines = [], []
        for vl in body:
            (fn_lines if fn_y is not None and vl.y0 >= fn_y - 1 else flow).append(vl)

        table_boxes = [t.bbox for t in tables]

        def in_table(vl):
            cy = (vl.y0 + vl.y1) / 2
            return any(b[0] - 2 <= vl.x0 <= b[2] and b[1] - 2 <= cy <= b[3] + 2 for b in table_boxes)

        emitted_tables = set()
        prev = None
        for vl in flow:
            if in_table(vl):
                idx = next(i for i, b in enumerate(table_boxes)
                           if b[1] - 2 <= (vl.y0 + vl.y1) / 2 <= b[3] + 2)
                if idx not in emitted_tables:
                    emitted_tables.add(idx)
                    self._emit_table(pno, tables[idx], flow)
                prev = None
                continue
            self._line(pno, vl, prev)
            prev = vl
        self._emit_footnotes(pno, fn_lines)

    def _line(self, pno: int, vl: VLine, prev: VLine | None):
        chars = [c for c in vl.chars]
        content = [c for c in chars if c.c.strip()]
        if not content:
            return
        first = content[0]
        text = vl.text.strip()

        # update marker (red bold-italic) anywhere on the line
        red = "".join(c.c for c in chars if c.color in RED_COLORS).strip()
        updated = None
        m = UPDATED_RE.search(red) or (UPDATED_RE.search(text) if "Italic" in first.font else None)
        if m:
            updated = m.group(0).strip("()")
            chars = [c for c in chars if c.color not in RED_COLORS] if red else chars
            content = [c for c in chars if c.c.strip()]
            if not content:  # marker alone on its line: attach to next heading/label
                self._pending_updated = updated
                return
            first = content[0]
            text = "".join(c.c for c in chars).strip()
        updated = updated or getattr(self, "_pending_updated", None)
        self._pending_updated = None

        body_chars, fn_refs = self._strip_fn_markers(chars)
        body_text = "".join(c.c for c in body_chars).strip()

        # headings / captions (bold >= 13.5pt)
        if "Bold" in first.font and first.size >= 13.5:
            level = 1 if first.size >= 19 else 2 if first.size >= 15.5 else 3
            if FIGURE_RE.match(body_text):
                self._open("caption", updated=updated)
                self._buf.add_line(pno, body_chars, fn_refs)
                return
            # continuation of a multi-line heading
            last = self.nodes[-1] if self.nodes else None
            if (self._buf is None and last and last.type == "heading" and last.level == level
                    and prev is not None and vl.y0 - prev.y1 < 12 and pno == last.pages[-1]):
                last.text = (last.text + " " + body_text).strip()
                last.sentences[0]["text"] = last.text
                last.sentences[0]["rects"] += _rects_for([(pno, c.bbox) for c in body_chars], 0, len(body_chars))
                last.sentences[0]["footnotes"] += [n for _, n in fn_refs]
                self.heading_stack[-1] = (level, last.text, self.heading_stack[-1][2] or updated)
                if updated and not last.updated_marker:
                    last.updated, last.updated_marker = updated, True
                return
            self._push_heading(level, body_text, updated, pno,
                               _rects_for([(pno, c.bbox) for c in body_chars], 0, len(body_chars)),
                               footnotes=[n for _, n in fn_refs])
            return

        # list items
        glyph = first.c
        is_num = bool(LIST_NUM_RE.match(text.split()[0])) and vl.x0 >= 80
        fi = next(i for i, c in enumerate(chars) if c is first)
        after = chars[fi + 1].c if fi + 1 < len(chars) else " "
        is_bullet = glyph in BULLET_GLYPHS and first.color != 0 and (glyph != "o" or not after.strip())
        if is_bullet or is_num:
            level = 1 if first.bbox[0] < 98 else 2 if first.bbox[0] < 140 else 3
            if not is_num and BULLET_GLYPHS[first.c] > 1:
                level = BULLET_GLYPHS[first.c]
            self._open("list_item", level=level, updated=updated)
            # drop the glyph / number itself
            k = next(i for i, c in enumerate(chars) if c is first) + (len(text.split(" ")[0]) if is_num else 1)
            self._buf_meta["number"] = text.split()[0] if is_num else None
            lead = 0
            while k + lead < len(chars) and not chars[k + lead].c.strip(): lead += 1
            rest, refs = self._strip_fn_markers(chars[k + lead:])
            # hanging indent: continuation lines align with the item text, not the marker
            self._buf_meta["cont_x"] = next((c.bbox[0] for c in rest if c.bbox != (0, 0, 0, 0)), None)
            self._buf.add_line(pno, rest, refs)
            return

        # continuation vs new paragraph (decided first: labels only open new paragraphs)
        new_para = True
        if self._buf is not None:
            if prev is None:  # first line on a new page: continue if the open block is unfinished
                new_para = bool(re.search(r"[.:;?!][\"”’)]*$", self._buf.s.rstrip()))
            else:
                gap = vl.y0 - prev.y0
                cont_x = self._buf_meta.get("cont_x")
                outdent = cont_x is not None and vl.x0 < cont_x - 10
                new_para = gap > 24 or outdent

        # run-in label: bold or italic 12pt text opening a margin paragraph and ending in ':'
        # (possibly wrapped onto a second line)
        styled = lambda c: ("Italic" in c.font or "Bold" in c.font) and c.size < 13.5
        partial = (self._buf_meta or {}).get("label_partial")
        if styled(first) and vl.x0 < 80 and (new_para or partial):
            lead = next(i for i, c in enumerate(chars) if c is first)
            run = []
            for c in chars[lead:]:
                if styled(c) or not c.c.strip():
                    run.append(c)
                else:
                    break
            label = "".join(c.c for c in run).strip()
            whole_line = len(run) == len(chars) - lead
            if not new_para:  # second line after a provisional (fully styled) first line
                self._buf_meta.pop("label_partial", None)
                combined = partial + " " + label
                if combined.endswith(":") and len(combined) < 160:
                    updated = updated or self._buf_meta.get("updated")
                    self._buf = self._buf_meta = None  # it was a wrapped label, not a paragraph
                    label = combined
                else:
                    label = None  # just a styled paragraph: fall through to continuation
            elif whole_line and not label.endswith(":") and len(label) < 120:
                # fully styled line without a colon: a styled paragraph, or the first line of a
                # wrapped label; keep it as paragraph text until the next line decides
                self._open("paragraph", updated=updated, label_partial=label, cont_x=vl.x0)
                self._buf.add_line(pno, *self._strip_fn_markers(chars[lead:]))
                return
            if label and label.endswith(":") and len(label) < 160:
                self._flush()
                self._end_label_scope()
                self._open("paragraph", label=label.rstrip(": ").strip(), updated=updated, page=pno)
                rest, refs = self._strip_fn_markers(chars[lead + len(run):])
                if "".join(c.c for c in rest).strip():
                    self._buf.add_line(pno, rest, refs)
                return
        elif partial:
            self._buf_meta.pop("label_partial", None)

        if new_para:
            self._open("paragraph", updated=updated)
        if self._buf_meta.get("cont_x") is None:
            self._buf_meta["cont_x"] = vl.x0
        self._buf.add_line(pno, body_chars, fn_refs)

    WHITE = 16777215  # table header text colour

    def _cell(self, pno: int, bbox, vlines: list[VLine]):
        """Text of one table cell, rebuilt from characters so footnote markers can be split out."""
        buf = _TextBuf()
        if bbox is None:
            return buf, False
        x0, y0, x1, y1 = bbox
        white = None
        for vl in vlines:
            cy = (vl.y0 + vl.y1) / 2
            if not (y0 - 1 <= cy <= y1 + 1):
                continue
            chars = [c for c in vl.chars if c.bbox != (0, 0, 0, 0)
                     and x0 - 1 <= (c.bbox[0] + c.bbox[2]) / 2 <= x1 + 1]
            while chars and not chars[0].c.strip(): chars = chars[1:]
            if not chars:
                continue
            ink = [c for c in chars if c.c.strip()]
            is_white = all(c.color == self.WHITE for c in ink)
            white = is_white if white is None else (white and is_white)
            body, refs = self._strip_fn_markers(chars)
            buf.add_line(pno, body, refs)
        return buf, bool(white)

    def _emit_table(self, pno: int, table, vlines: list[VLine]):
        self._flush()
        rows = []  # (cells_text, cell_footnotes, is_header, row_bbox)
        for row in table.rows:
            texts, fns, whites = [], [], []
            for bb in row.cells:
                buf, white = self._cell(pno, bb, vlines)
                texts.append(re.sub(r"\s+", " ", buf.s).strip())
                fns.append([n for _, n in buf.fn_refs])
                if buf.s.strip():
                    whites.append(white)
            if not any(texts):
                continue  # spacer row
            rows.append((texts, fns, bool(whites) and all(whites), row.bbox))
        # merge leading white-text rows column-wise into one header
        header, hdr_fns = [], []
        while rows and rows[0][2]:
            texts, fns, _, _ = rows.pop(0)
            if not header:
                header, hdr_fns = list(texts), [list(f) for f in fns]
            else:
                header = [(a + " " + b).strip() for a, b in zip(header, texts)]
                hdr_fns = [a + b for a, b in zip(hdr_fns, fns)]
        ncols = len(table.rows[0].cells) if table.rows else 0
        last = self.nodes[-1] if self.nodes else None
        if (last and last.type == "table" and last.pages[-1] == pno - 1
                and len(last.table["header"]) == ncols and (not header or header == last.table["header"])):
            node = last  # continuation of a table from the previous page (repeated header dropped)
            node.pages.append(pno)
            tid = node.table["id"]
        else:
            tid = f"p{pno}.t{sum(1 for n in self.nodes if n.type == 'table' and n.pages[0] == pno) + 1}"
            caption = last if last and last.type == "caption" else None
            node = Node(id=f"n{len(self.nodes) + 1:04d}", type="table", text=caption.text if caption else "",
                        heading_path=self._path(),
                        updated=(caption.updated if caption else None) or self._inherited_updated(),
                        updated_marker=bool(caption and caption.updated_marker), pages=[pno],
                        table={"id": tid, "caption": caption.text if caption else None, "header": header,
                               "header_footnotes": sorted({n for f in hdr_fns for n in f}),
                               "caption_footnotes": [n for s in (caption.sentences if caption else [])
                                                     for n in s.get("footnotes", [])],
                               "rows": [], "needs_vision": True})
            self.nodes.append(node)
        hdr = node.table["header"]
        for texts, fns, is_hdr, rb in rows:
            if is_hdr and texts == hdr:
                continue
            ri = len(node.table["rows"]) + 1
            node.table["rows"].append(texts)
            cells = [f"{hdr[ci] if ci < len(hdr) else f'col{ci+1}'}: {c}" for ci, c in enumerate(texts) if c]
            node.sentences.append({"id": f"{tid}.r{ri:02d}", "text": " | ".join(cells), "page": pno,
                                   "rects": [[pno, *[round(v, 1) for v in rb]]], "links": [],
                                   "footnotes": sorted({n for f in fns for n in f}), "cells": texts})

    def _emit_footnotes(self, pno: int, fn_lines: list[VLine]):
        if not fn_lines:
            return
        self._flush_saved = (self._buf, self._buf_meta)  # footnotes must not break the body flow
        self._buf, self._buf_meta = None, None
        cur_num, buf = None, None

        def close():
            if cur_num is None or buf is None:
                return
            text = buf.s.strip()
            rects = _rects_for(buf.geo, 0, len(buf.text))
            node = Node(id=f"fn{cur_num}", type="footnote", text=text, heading_path=self._path(),
                        pages=[pno], footnote_number=cur_num,
                        sentences=[{"id": f"fn{cur_num}", "text": text, "page": pno, "rects": rects,
                                    "links": self._links_for(rects), "footnotes": []}])
            self.footnotes[cur_num] = node

        for vl in fn_lines:
            first = next(c for c in vl.chars if c.c.strip())
            if first.size <= 8 and first.c.isdigit() and vl.x0 < 80:
                close()
                digits = ""
                k = 0
                for k, c in enumerate(vl.chars):  # noqa: B007 - k is used after the loop
                    if c.c.isdigit() and c.size <= 8: digits += c.c
                    elif c.c.strip(): break
                cur_num, buf = int(digits), _TextBuf()
                buf.add_line(pno, vl.chars[k:])
            elif buf is not None:
                buf.add_line(pno, vl.chars)
        close()
        self._buf, self._buf_meta = self._flush_saved

    # -- output
    def to_json(self) -> dict:
        return {
            "source": Path(self.doc.name).name,
            "page_count": self.doc.page_count,
            "printed_pages": self.printed_page,
            "nodes": [asdict(n) for n in self.nodes],
            "footnotes": {k: asdict(v) for k, v in sorted(self.footnotes.items())},
        }


def section_slice(doc_json: dict, section_prefix: str) -> dict:
    """Keep only nodes under the level-1 heading starting with ``section_prefix`` (e.g. 'VIII.')."""
    keep, on = [], False
    for n in doc_json["nodes"]:
        if n["type"] == "heading" and n["level"] == 1:
            on = n["text"].startswith(section_prefix)
        if on:
            keep.append(n)
    refs = {f for n in keep for s in n["sentences"] for f in s.get("footnotes", [])}
    refs |= {f for n in keep if n.get("table") for f in
             n["table"].get("header_footnotes", []) + n["table"].get("caption_footnotes", [])}
    out = dict(doc_json, nodes=keep)
    out["footnotes"] = {k: v for k, v in doc_json["footnotes"].items() if int(k) in refs}
    return out


def render_markdown(doc_json: dict) -> str:
    """Human/LLM-readable rendering with sentence ids, for review and prompting."""
    lines = []
    for n in doc_json["nodes"]:
        upd = f" [{n['updated']}]" if n.get("updated") and n.get("updated_marker") else ""
        if n["type"] == "heading":
            fns = "".join(f"[^{f}]" for f in n["sentences"][0].get("footnotes", []))
            lines.append(f"\n{'#' * (n['level'] + 1)} {n['text']}{fns}{upd}  <{n['sentences'][0]['id']}>")
        elif n["type"] == "table":
            t = n["table"]
            fmark = lambda fs: "".join(f"[^{f}]" for f in fs)
            lines.append(f"\n[TABLE {t['id']}] {t['caption'] or ''}{fmark(t.get('caption_footnotes', []))}{upd}")
            lines.append("  header: " + " | ".join(t["header"]) + fmark(t.get("header_footnotes", [])))
            for s in n["sentences"]:
                lines.append(f"  <{s['id']}> " + " | ".join(s["cells"]) + fmark(s["footnotes"]))
        elif n["type"] == "caption":
            continue
        else:
            indent = "  " * n["level"] + ((n.get("number") or "-") + " " if n["type"] == "list_item" else "")
            label = f"**{n['label']}:** " if n.get("label") else ""
            body = " ".join(
                f"<{s['id']}> {s['text']}" + "".join(f"[^{f}]" for f in s["footnotes"]) for s in n["sentences"])
            lines.append(f"\n{indent}{label}{body}{upd if n['type'] != 'heading' else ''}")
    if doc_json.get("footnotes"):
        lines.append("\n---")
        for k, fn in doc_json["footnotes"].items():
            lines.append(f"[^{k}]: {fn['text']}")
    return "\n".join(lines).strip() + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pdf, out_dir = sys.argv[1], Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = GuideParser(pdf).parse().to_json()
    (out_dir / "guide_structure.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    (out_dir / "guide.md").write_text(render_markdown(doc), encoding="utf-8")
    for prefix in sys.argv[3:]:
        sec = section_slice(doc, prefix)
        tag = prefix.strip(".")
        (out_dir / f"section_{tag}.json").write_text(json.dumps(sec, indent=1, ensure_ascii=False), encoding="utf-8")
        (out_dir / f"section_{tag}.md").write_text(render_markdown(sec), encoding="utf-8")
        n_sent = sum(len(n["sentences"]) for n in sec["nodes"])
        print(f"section {prefix}: {len(sec['nodes'])} nodes, {n_sent} sentences, {len(sec['footnotes'])} footnotes")
    print(f"whole guide: {len(doc['nodes'])} nodes, {sum(len(n['sentences']) for n in doc['nodes'])} sentences")
