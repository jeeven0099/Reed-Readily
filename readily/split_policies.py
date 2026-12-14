"""Split CalOptima P&P PDFs into clause-level pieces for search.

For every policy PDF this produces:
  * a policy record: id, title, dates, which programs it applies to (from the ☒/☐ boxes),
    purpose, top-level clause headings, references (APLs, other policies), revision history;
  * pieces ("chunks"): the policy's clauses, cut at the lowest level that still reads as one
    rule, each with its outline label (e.g. III.A.1.a), pages, and a context string (policy
    title + parent clauses) for embedding; plus the glossary's definitions;
  * tables.json: each table inside a clause kept as a grid (header, rows, and which rows each
    search piece holds, with a hash of that piece's text) so the Policies tab can draw it.

Layout facts this relies on (checked across the Medi-Cal set):
  * sections are bold roman-numeral headings at the left margin: I. PURPOSE, II. POLICY, ...
  * clause depth is set by indentation (A. at x~90, 1. at ~109, a. at ~127, i. at ~145)
  * the footer "Page N of M ..." sits at the bottom; page 1 has a header block on the right
  * glossary, revision history and approvals are ruled tables
  * the text is all there is: no P&P carries a picture or diagram (only the page-1 logo and
    "DRAFT" watermarks), so one in an uploaded P&P is named in a warning for Alex to check

Usage:
  python -I readily/split_policies.py --src "../Public Policies" --out data/policies
  python -I readily/split_policies.py --src "../Public Policies" --out data/policies --show GG.1354
Self-contained (no local imports) so it can run with -I on downloaded PDFs.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pymupdf

MAX_WORDS = 200          # a clause plus its sub-clauses is kept whole up to this size
LEAD_IN_WORDS = 15       # a short "...shall:" lead-in is not a piece of its own
X_TOL = 6.0              # points of indentation treated as the same level
X_LOOSE = 14.0           # a misaligned marker still joins a level if it is that level's next marker
PROGRAMS = ("Medi-Cal", "OneCare", "PACE", "Administrative")

SECTION_NAMES = {        # heading text -> canonical name
    "PURPOSE": "PURPOSE", "POLICY": "POLICY", "PROCEDURE": "PROCEDURE", "PROCEDURES": "PROCEDURE",
    "DEFINITIONS": "DEFINITIONS", "ATTACHMENT(S)": "ATTACHMENTS", "ATTACHMENTS": "ATTACHMENTS",
    "REFERENCE(S)": "REFERENCES", "REFERENCES": "REFERENCES",
    "REGULATORY AGENCY APPROVAL(S)": "APPROVALS", "REGULATORY AGENCY APPROVALS": "APPROVALS",
    "REGULATORY AGENCY APPROVAL": "APPROVALS", "BOARD ACTION(S)": "BOARD", "BOARD ACTIONS": "BOARD",
    "BOARD ACTION": "BOARD", "REVISION HISTORY": "REVISIONS", "REVIEW HISTORY": "REVISIONS",
    "REVIEW/REVISION HISTORY": "REVISIONS", "GLOSSARY": "GLOSSARY",
}
BODY = {"POLICY", "PROCEDURE"}   # sections cut into searchable pieces (DEFINITIONS -> definitions)
HEADING = re.compile(r"^([IVX]+)\.\s*([A-Z][A-Z ()/&,\-’']+)$")
MODAL = re.compile(r"\b(shall|must|may|will|should|required|requires|responsible|ensure)\b", re.I)
MARKER = re.compile(r"^\(?([A-Z]{1,2}|[a-z]{1,2}|\d{1,2}|[ivxlc]{1,6}|[IVXLC]{1,6})[.)](?=\s|[A-Z“\"(])\s*")
BULLET = re.compile(r"^[•▪◦●○■□]\s*|^[o\-–]\s+")
POLICY_ID = re.compile(r"\b([A-Z]{2,3}\.\d{4}[a-z]?)\b")
APL = re.compile(r"\b(?:APL|All Plan Letter(?: \(APL\))?)\s*(\d{2}-\d{3})")
FOOTER = re.compile(r"^Page \d+ of \d+")


# ---------------------------------------------------------------- outline markers

ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}


def roman_value(tok: str) -> int | None:
    t = tok.lower()
    if not t or any(c not in ROMAN for c in t):
        return None
    total = 0
    for a, b in zip(t, t[1:] + " "):
        v = ROMAN[a]
        total += -v if b != " " and ROMAN[b] > v else v
    canon = {}
    for n in range(1, 40):
        r, m = "", n
        for v, sym in ((10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
            while m >= v:
                r, m = r + sym, m - v
        canon[n] = r
    return total if canon.get(total) == t else None


def readings(tok: str) -> dict[str, int]:
    """Every way to read a marker token: kind -> position in its sequence."""
    out = {}
    if tok == "•":
        return {"bullet": 0}
    if tok.isdigit():
        return {"num": int(tok)}
    letters = lambda s: (ord(s[0].lower()) - 96) + (26 if len(s) == 2 and s[0] == s[1] else 0)
    if tok.islower():
        if len(tok) == 1 or (len(tok) == 2 and tok[0] == tok[1]):
            out["low"] = letters(tok)
        if (v := roman_value(tok)) is not None:
            out["rom"] = v
    elif tok.isupper():
        if len(tok) == 1 or (len(tok) == 2 and tok[0] == tok[1]):
            out["up"] = letters(tok)
        if (v := roman_value(tok)) is not None:
            out["ROM"] = v
    return out


def is_first(tok: str) -> bool:
    return tok == "•" or 1 in readings(tok).values()


def follows(prev: str, tok: str, gap: int = 3, repeat: bool = False) -> bool:
    """tok can come after prev in the same list (skipping up to gap-1; repeat allows a
    duplicated number, which the source PDFs sometimes have, e.g. GG.1505 has two '13.')."""
    if prev == "•" or tok == "•":
        return prev == tok
    a, b = readings(prev), readings(tok)
    lo = 0 if repeat else 1
    return any(lo <= b[k] - a[k] <= gap for k in a.keys() & b.keys())


def split_marker(text: str) -> tuple[str | None, str]:
    """('A', rest) for a clause marker at the start of a line, else (None, text)."""
    m = MARKER.match(text)
    if m:
        rest = text[m.end():]
        # "U.S. Code" is wrapped text, not a marker ("A.1.f." and "e.g." never match MARKER)
        tight = m.end() == len(m.group(0).rstrip())
        if rest and not (tight and re.match(r"^[A-Za-z]\.", rest)):
            return m.group(1), rest
    m = BULLET.match(text)
    if m and text[m.end():]:
        return "•", text[m.end():]
    return None, text


# ---------------------------------------------------------------- reading the PDF

@dataclass
class Line:
    page: int
    x: float
    y: float
    text: str
    bold: bool


@dataclass
class Table:
    page: int
    y: float
    rows: list[list[str]]


FIG_MIN = 20.0      # points: a drawn shape at least this wide and tall is a diagram box, not a rule or a tick box
IMG_MIN = 36.0      # points shown on the page, and 16 pixels, for an image to be a picture
LOGO_Y = 130.0      # page 1's logo sits above this


def _opaque(o) -> bool:
    return o is None or o >= 0.9   # "DRAFT" watermarks are drawn half see-through


def figures_on(pg, drawings: list[dict], ruled: list) -> list[str]:
    """What on this page the text cannot carry: "picture" (an image of real size) and/or "diagram"
    (solid shapes a box or more in size, outside every ruled table). Across the 373 CalOptima PDFs
    this finds nothing: their only images are the page-1 logo and 1-pixel-tall invisible stamps,
    and their only large shapes outside tables are half see-through "DRAFT" watermarks."""
    kinds = []
    for im in pg.get_image_info():
        r = pymupdf.Rect(im["bbox"])
        if pg.number == 0 and r.y1 < LOGO_Y:
            continue
        if r.width >= IMG_MIN and r.height >= IMG_MIN and im.get("width", 0) >= 16 and im.get("height", 0) >= 16:
            kinds.append("picture")
            break
    near = [pymupdf.Rect(b.x0 - 3, b.y0 - 3, b.x1 + 3, b.y1 + 3) for b in ruled]
    for d in drawings:
        r = d["rect"]
        if r.width < FIG_MIN or r.height < FIG_MIN:
            continue
        if any(b.intersects(r) for b in near):   # a table's cells and shading (its found edge can sit inside the ruling)
            continue
        fill, stroke = d.get("fill"), d.get("color")
        seen_fill = fill is not None and _opaque(d.get("fill_opacity")) and min(fill) < 0.95   # white hides, it doesn't draw
        seen_line = stroke is not None and _opaque(d.get("stroke_opacity"))
        if seen_fill or seen_line:
            kinds.append("diagram")
            break
    return kinds


def read_pdf(path: Path):
    """Body lines in reading order (rows merged, footer dropped, table cells removed), tables, and
    the pages holding a picture or diagram ({page: ["picture", "diagram"]})."""
    doc = pymupdf.open(path)
    lines, tables, figures = [], [], {}
    for pg in doc:
        pno = pg.number + 1
        boxes = []
        # find_tables costs ~1-2s a page; CalOptima tables are ruled, so pages with
        # (almost) no drawn lines cannot hold one.
        drawings = pg.get_drawings()
        found = pg.find_tables().tables if len(drawings) >= 4 else []
        kinds = figures_on(pg, drawings, [pymupdf.Rect(t.bbox) for t in found])
        if kinds:
            figures[pno] = kinds
        for t in found:
            rows = [[re.sub(r"\s+", " ", c or "").strip() for c in r] for r in t.extract()]
            if pno == 1 and any(c.startswith(("Policy:", "Applicable to")) for r in rows for c in r):
                continue    # some PDFs draw the page-1 header block as a ruled box: read it as lines
            boxes.append(pymupdf.Rect(t.bbox))
            tables.append(Table(pno, t.bbox[1], rows))
        rows = collections.defaultdict(list)
        for b in pg.get_text("dict", sort=True)["blocks"]:
            for l in b.get("lines", []):
                text = "".join(s["text"] for s in l["spans"])
                if not text.strip():
                    continue
                r = pymupdf.Rect(l["bbox"])
                if any(bx.contains(pymupdf.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)) for bx in boxes):
                    continue
                key = next((k for k in rows if abs(k - r.y0) < 2.5), r.y0)
                rows[key].append((r.x0, text.strip(), "Bold" in l["spans"][0]["font"]))
        for y in sorted(rows):
            parts = sorted(rows[y])
            text = re.sub(r"\s+", " ", " ".join(p[1] for p in parts)).strip()
            if y > 745 or FOOTER.match(text):
                continue
            lines.append(Line(pno, parts[0][0], y, text, parts[0][2]))
    return doc.page_count, lines, tables, figures


def figure_warning(figures: dict[int, list[str]]) -> str | None:
    """One plain sentence for Alex: which pages hold something Reed can't read."""
    if not figures:
        return None
    def pages(kind: str) -> list[int]:
        return [p for p, k in sorted(figures.items()) if kind in k]
    def say(ps: list[int]) -> str:
        return ("page " if len(ps) == 1 else "pages ") + (", ".join(map(str, ps[:-1])) + " and " if len(ps) > 1 else "") + str(ps[-1])
    what = [f"a picture on {say(pages('picture'))}" if pages("picture") else "",
            f"a diagram on {say(pages('diagram'))}" if pages("diagram") else ""]
    return (f"This P&P has {' and '.join(w for w in what if w)}. Reed reads only the text, so anything shown "
            "only in a picture or diagram (such as a flowchart's steps) is not searched or checked: open the PDF "
            "and check those pages yourself.")


def iso(d: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", d or "")
    return datetime(int(m.group(3)), int(m.group(1)), int(m.group(2))).date().isoformat() if m else None


def parse_header(lines: list[Line], first_heading_y: float) -> tuple[dict, set[int]]:
    """Key/value block at the top right of page 1. Returns fields and the indexes it used."""
    keys = {"Policy:": "policy", "Title:": "title", "Department:": "department", "Section:": "section",
            "CEO Approval:": "ceo_approval", "Effective Date:": "effective", "Revised Date:": "revised",
            "Applicable to:": "applies"}
    out, used, cur = collections.defaultdict(list), set(), None
    for i, ln in enumerate(lines):
        if ln.page != 1 or ln.y >= first_heading_y:
            continue
        used.add(i)
        text = ln.text
        for k, name in keys.items():
            if text.startswith(k):
                cur, text = name, text[len(k):].strip()
                break
        if cur and text:
            out[cur].append(text)
    joined = {k: " ".join(v) for k, v in out.items()}
    applies_text = " ".join(out.get("applies", []))
    applies = [p for p in PROGRAMS if re.search(rf"[☒☑]\s*{re.escape(p)}", applies_text)]
    return {
        "policy": joined.get("policy", "").split(" ")[0] or None,
        "title": joined.get("title"),
        "department": joined.get("department"),
        "section": joined.get("section"),
        "effective": iso(joined.get("effective", "")),
        "revised": iso(joined.get("revised", "")),
        "ceo_approval": iso(joined.get("ceo_approval", "")),
        "applies": applies,
        "applies_found": bool(re.search(r"[☒☑☐]", applies_text)),
    }, used


# ---------------------------------------------------------------- clause tree

@dataclass
class Node:
    marker: str | None             # "A", "1", "a", "i", "•", or None for a paragraph
    label: str
    x: float
    parts: list[tuple[str, int]] = field(default_factory=list)   # (text, page)
    children: list["Node"] = field(default_factory=list)
    table: bool = False
    grid: dict | None = None       # a table's cells as the PDF has them: page, header, rows (one per part)

    @property
    def text(self) -> str:
        return join_text(p[0] for p in self.parts)

    def words(self) -> int:
        return len(self.text.split()) + sum(c.words() for c in self.children)


def join_text(pieces) -> str:
    out = ""
    for p in pieces:
        if out.endswith("-") and p[:1].islower():
            out = out + p                      # word broken across lines
        else:
            out = (out + " " + p) if out else p
    return out.strip()


def build_tree(section_label: str, items: list, diag: dict) -> Node:
    """items: Line or Table in reading order. Indentation decides depth; marker order guards it."""
    root = Node(None, section_label, -1.0)
    stack = [root]

    def child_label(parent: Node, marker: str | None) -> str:
        if marker == "•":
            return f"{parent.label}.•{sum(1 for c in parent.children if c.marker == '•') + 1}"
        if marker is None:
            return f"{parent.label}.¶{sum(1 for c in parent.children if c.marker is None) + 1}"
        return f"{parent.label}.{marker}"

    left = []   # the clause chain a paragraph last closed, in case the next marker continues it

    def add_paragraph(text: str, page: int, x: float):
        if len(stack) > 1 and stack[-1].x >= x - X_TOL:
            left[:] = list(stack)
        while len(stack) > 1 and stack[-1].x >= x - X_TOL:
            stack.pop()
        host = stack[-1]
        if host.children:
            last = host.children[-1]
            if last.marker is None and not last.table:
                last.parts.append((text, page))
                return
            para = Node(None, child_label(host, None), x)
            para.parts.append((text, page))
            host.children.append(para)
        else:
            host.parts.append((text, page))

    for it in items:
        if isinstance(it, Table):
            host = stack[-1]
            t = Node(None, child_label(host, None) + "(table)", host.x + 1, table=True)
            header = it.rows[0] if it.rows else []
            body = it.rows[1:] if len(it.rows) > 1 else it.rows
            for r in body:
                cells = [f"{h}: {c}" if h and h != c else c for h, c in zip(header, r) if c]
                t.parts.append(("; ".join(cells), it.page))
            t.grid = {"page": it.page, "header": header if len(it.rows) > 1 else [], "rows": body}
            if t.parts:
                host.children.append(t)
            continue
        marker, rest = split_marker(it.text)
        accepted, x_fixed = False, None
        if marker:
            same = [n for n in stack[1:] if abs(n.x - it.x) < X_TOL]
            if same and follows(same[-1].marker, marker, repeat=True):
                lvl = stack.index(same[-1])
                del stack[lvl:]
                accepted = True
            elif it.x > stack[-1].x + X_TOL and is_first(marker) and not same:
                accepted = True
            elif same and is_first(marker) and marker != "•" and same[-1].marker == "•":
                lvl = stack.index(same[-1])
                del stack[lvl:]
                accepted = True
            elif (back := [n for n in left[1:] if n not in stack and abs(n.x - it.x) < X_TOL
                           and follows(n.marker, marker)]):
                # an unnumbered note (e.g. a table footnote set left of the clause indent) closed
                # this list; the marker shows the list goes on, so reopen it
                stack[:] = left[:left.index(back[-1])]
                accepted = True
            else:   # misaligned in the PDF: join the nearest level whose next marker this is
                near = [n for n in stack[1:] if abs(n.x - it.x) < X_LOOSE and follows(n.marker, marker)]
                if near:
                    level = min(near, key=lambda n: abs(n.x - it.x))
                    diag["misaligned_markers"].append(f"p{it.page}: {it.text[:50]} (x {it.x:.0f} vs {level.x:.0f})")
                    x_fixed = level.x
                    del stack[stack.index(level):]
                    accepted = True
            # "(60) calendar days" at the start of a line is wrapped text, not a clause
            if not accepted and not re.match(r"\(\d+\)", it.text):
                diag["rejected_markers"].append(f"p{it.page}: {it.text[:70]}")
        if accepted:
            parent = stack[-1]
            if any(c.label == child_label(parent, marker) for c in parent.children):
                diag["duplicate_labels"].append(f"{parent.label}.{marker}")
                marker_label = child_label(parent, marker) + "'"
            else:
                marker_label = child_label(parent, marker)
            node = Node(marker, marker_label, x_fixed if x_fixed is not None else it.x)
            node.parts.append((rest, it.page))
            parent.children.append(node)
            stack.append(node)
        else:
            add_paragraph(it.text, it.page, it.x)
    return root


# ---------------------------------------------------------------- pieces

def render(node: Node, depth: int = 0) -> list[tuple[str, int]]:
    """Node + descendants as indented lines, each with its first page."""
    out = []
    head = (node.marker + ". " if node.marker and node.marker != "•" else "• " if node.marker == "•" else "")
    if node.parts:
        out.append(("  " * depth + head + node.text, node.parts[0][1]))
    for c in node.children:
        out += render(c, depth + 1)
    return out


LEAD_SENTENCE_MAX = 60   # words of a parent's first sentence carried into a child's search text
SHORT_ROW_WORDS = 12     # a table row this short (header, section title, wrapped cell) is not a rule


def lead_in_of(text: str) -> str:
    """A parent clause's first sentence (whole, up to LEAD_SENTENCE_MAX words): what its
    children are sub-items of."""
    first = re.split(r"(?<=[.;:])\s+(?=[A-Z(0-9])", text, maxsplit=1)[0]
    words = first.split()
    return " ".join(words[:LEAD_SENTENCE_MAX]) + (" …" if len(words) > LEAD_SENTENCE_MAX or first != text else "")


def table_row_groups(parts: list[tuple[str, int]]) -> list[tuple[str, int, list[int]]]:
    """Table rows as pieces; a short row (header, section title, cell text wrapped onto its own
    row, a stray footnote word) joins the next row, or the previous one if it is the last.
    Each piece also says which rows (indexes into parts) it holds, so the page can show it in its grid."""
    rows, carry = [], None
    for i, (text, page) in enumerate(parts):
        held = [i]
        if carry:
            text, page, held, carry = carry[0] + " " + text, carry[1], carry[2] + held, None
        if len(text.split()) < SHORT_ROW_WORDS:
            carry = (text, page, held)
            continue
        rows.append((text, page, held))
    if carry:
        rows = (rows[:-1] + [(rows[-1][0] + " " + carry[0], rows[-1][1], rows[-1][2] + carry[2])]
                if rows else [carry])
    return rows


def text_sha(text: str) -> str:
    """Short fingerprint of a piece's text: a stored table grid is shown only while its pieces still match."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def table_rows(parts: list[tuple[str, int]]) -> list[tuple[str, int]]:
    return [(text, page) for text, page, _ in table_row_groups(parts)]


def pieces_for(section: str, root: Node, policy: dict, diag: dict) -> list[dict]:
    pid, title = policy["policy"], policy["title"]
    chunks = []

    def make(node: Node, lines: list[tuple[str, int]], ancestors: list[Node], kind: str, label: str):
        text = "\n".join(l[0].rstrip() for l in lines).strip()
        if not text:
            return
        page_map, off = [], 0
        for l, p in lines:
            page_map.append([off, p])
            off += len(l.rstrip()) + 1
        ctx = [f"{pid} – {title}", section.title()]
        for a in ancestors:
            if a.parts:
                ctx.append(f"{a.label.split('.', 1)[-1]} " + lead_in_of(a.text))
        body_text = text
        chunks.append({
            "id": f"{pid}:{label}", "policy": pid, "label": label, "section": section, "kind": kind,
            "text": body_text, "context_text": "\n".join(ctx) + "\n" + body_text,
            "page_start": min(p for _, p in page_map), "page_end": max(p for _, p in page_map),
            "page_map": page_map, "words": len(body_text.split()),
            "policies_cited": sorted(set(POLICY_ID.findall(body_text)) - {pid}),
            "apls_cited": sorted(set(APL.findall(body_text))),
        })

    def emit_table(node: Node, ancestors: list[Node]) -> list[list[int]]:
        """A table's pieces; returns, per piece made, the grid rows it holds."""
        held, everything = [], list(range(len(node.parts)))
        if len(node.parts) > 1:
            # one row per piece: each row is one rule (e.g. one level of care with its own
            # notification and validation), and a piece mixing rows matches no question well
            rows = table_row_groups(node.parts)
            for i, (row, page, idx) in enumerate(rows, 1):
                n = len(chunks)
                make(node, [(row, page)], ancestors, "table", node.label if len(rows) == 1 else f"{node.label}#{i}")
                held += [idx] * (len(chunks) - n)
            return held
        n = len(chunks)
        if node.words() > MAX_WORDS:
            split_long(node, ancestors)
        else:
            make(node, render(node), ancestors, "table", node.label)
        return [everything] * (len(chunks) - n)

    def emit(node: Node, ancestors: list[Node]):
        if node.table:
            n = len(chunks)
            held = emit_table(node, ancestors)
            if node.grid and held:
                diag.setdefault("tables", []).append({
                    "label": node.label, **node.grid,
                    "pieces": [{"id": c["id"], "rows": r, "sha": text_sha(c["text"])}
                               for c, r in zip(chunks[n:], held)]})
            return
        if node.words() <= MAX_WORDS or not node.children:
            if node.words() > MAX_WORDS and not node.children:
                split_long(node, ancestors)
            else:
                make(node, render(node), ancestors, "table" if node.table else "clause", node.label)
            return
        own = node.text
        lead_in = len(own.split()) < LEAD_IN_WORDS and (own.rstrip().endswith((":", "following")) or not MODAL.search(own))
        if own and not lead_in:
            make(node, [(own, node.parts[0][1])], ancestors, "clause", node.label)
        for c in node.children:
            emit(c, ancestors + [node])

    def split_long(node: Node, ancestors: list[Node]):
        """A single clause over MAX_WORDS: split at sentence ends, keep the parts in order."""
        diag["long_clauses"] += 1
        sents = re.split(r"(?<=[.;])\s+(?=[A-Z(])", node.text)
        buf, n, page = [], 1, node.parts[0][1]
        if node.table:
            sents = [p[0] for p in node.parts]
        for s in sents + [None]:
            if s is None or (buf and len(" ".join(buf + [s]).split()) > MAX_WORDS):
                make(node, [(" ".join(buf), page)], ancestors, "table" if node.table else "clause",
                     f"{node.label}#{n}")
                buf, n = [], n + 1
            if s is not None:
                buf.append(s)

    if root.parts:     # text under the heading before the first clause
        make(root, [(root.text, root.parts[0][1])], [], "clause", f"{root.label}.¶0")
    for c in root.children:
        emit(c, [])
    return chunks


# ---------------------------------------------------------------- one policy

TERM_START = re.compile(r"^([A-Z0-9“\"(][^:]{0,120}?):\s")


def definitions_from_lines(lines: list[Line]) -> list[tuple[str, str, tuple[int, int]]]:
    """'Term: definition' paragraphs. A new term starts a paragraph (blank-line gap or new
    page) at the section's left margin; deeper lines (sub-lists) belong to the current term."""
    if not lines:
        return []
    margin = collections.Counter(round(l.x) for l in lines).most_common(1)[0][0]   # stray lines aside
    out, prev = [], None
    for l in lines:
        gap = prev is None or l.page != prev.page or l.y - prev.y > 18
        m = TERM_START.match(l.text)
        if gap and m and abs(l.x - margin) < 4:
            out.append([m.group(1).strip(), [l.text[m.end():]], l.page, l.page])
        elif out:
            out[-1][1].append(l.text)
            out[-1][3] = l.page
        prev = l
    return [(t, join_text(parts), (p0, p1)) for t, parts, p0, p1 in out]


def glossary_header(row: list[str]) -> bool:
    """A glossary table's header row: "Term | Definition", or "Term | Definitions" (GG.1510,
    HH.1109), possibly with empty cells where a page's table has extra columns."""
    cells = [c.strip().lower() for c in row if c and c.strip()]
    return len(cells) == 2 and cells[0] in ("term", "terms") and cells[1] in ("definition", "definitions")


def definition_piece(policy: dict, term: str, d: str, pages: tuple[int, int]) -> dict:
    text = f"{term}: {d}"
    return {"id": f"{policy['policy']}:GLOSSARY:{term}", "policy": policy["policy"],
            "label": f"GLOSSARY:{term}", "section": "GLOSSARY", "kind": "definition",
            "text": text, "context_text": f"{policy['policy']} – {policy['title']}\nDefinition\n{text}",
            "page_start": pages[0], "page_end": pages[1], "page_map": [[0, pages[0]]],
            "words": len(text.split()), "policies_cited": sorted(set(POLICY_ID.findall(text))),
            "apls_cited": sorted(set(APL.findall(text)))}


def split_policy(path: Path) -> tuple[dict, list[dict], dict]:
    diag = {"rejected_markers": [], "misaligned_markers": [], "duplicate_labels": [], "long_clauses": 0, "warnings": []}
    n_pages, lines, tables, figures = read_pdf(path)
    if note := figure_warning(figures):
        diag["warnings"].append(note)

    heads = []
    for i, ln in enumerate(lines):
        m = HEADING.match(ln.text)
        if m and ln.x < 85 and ln.bold:   # headings sit at x 54-77; clause markers start ~90
            heads.append((i, m.group(1), SECTION_NAMES.get(m.group(2).strip(), m.group(2).strip())))
    first_y = lines[heads[0][0]].y if heads and lines[heads[0][0]].page == 1 else 270.0
    header, used = parse_header(lines, first_y)
    pid_file = (re.match(r"[A-Z]{2,3}\.\d{4}[a-z]?", path.stem) or [path.stem])[0]
    header["policy"] = header["policy"] or pid_file
    if header["policy"] != pid_file:
        diag["warnings"].append(f"header id {header['policy']} != file id {pid_file}")
    if not header["applies_found"]:
        diag["warnings"].append("no applicability checkboxes found")
    if not heads:
        diag["warnings"].append("no section headings found")

    # assign every line and table to the section it falls under
    def pos(page, y):
        return (page, y)
    bounds = [(pos(lines[i].page, lines[i].y), roman, name) for i, roman, name in heads]
    sections = collections.OrderedDict()
    for roman, name in [(b[1], b[2]) for b in bounds]:
        sections.setdefault((roman, name), [])
    head_idx = {h[0] for h in heads}

    def owner(p):
        cur = None
        for b in bounds:
            if b[0] <= p:
                cur = (b[1], b[2])
        return cur

    flow = [(pos(l.page, l.y), l) for i, l in enumerate(lines) if i not in used and i not in head_idx]
    flow += [(pos(t.page, t.y), t) for t in tables]
    flow.sort(key=lambda e: e[0])
    orphan = 0
    for p, it in flow:
        o = owner(p)
        if o is None:
            orphan += 1
            continue
        sections[o].append(it)
    if orphan:
        diag["warnings"].append(f"{orphan} lines before the first heading (not header)")

    policy = {**header, "file": path.name, "folder": path.parent.name, "pages": n_pages,
              "sections": [n for _, n in sections], "purpose": None, "outline": [],
              "attachments": [], "references": [], "apls_cited": [], "policies_cited": [],
              "revision_history": [], "in_scope": "Medi-Cal" in header["applies"]}
    chunks: list[dict] = []
    body_words = 0
    for (roman, name), items in sections.items():
        texts = [it for it in items if isinstance(it, Line)]
        tabs = [it for it in items if isinstance(it, Table)]
        if name == "PURPOSE":
            policy["purpose"] = join_text(l.text for l in texts)
        elif name == "DEFINITIONS" or (name == "GLOSSARY" and texts and not tabs):
            # AA.1000 (the Medi-Cal glossary) writes terms as "Term: definition" paragraphs
            chunks += [definition_piece(policy, term, d, pages)
                       for term, d, pages in definitions_from_lines(texts)]
        elif name in BODY:
            root = build_tree(roman, items, diag)
            body_words += sum(len(l.text.split()) for l in texts) + sum(
                len(" ".join(c for c in r if c).split()) for t in tabs for r in t.rows)
            policy["outline"] += [f"{c.label} {' '.join(c.text.split()[:12])}" for c in root.children
                                  if c.marker and c.text]
            chunks += pieces_for(name, root, policy, diag)
        elif name in ("ATTACHMENTS", "REFERENCES"):
            # lists only (not evidence); their lettering errors are not worth reporting
            root = build_tree(roman, items, {"rejected_markers": [], "misaligned_markers": [],
                                             "duplicate_labels": []})
            entries = [n.text for n in root.children if n.text] or ([root.text] if root.text else [])
            policy["attachments" if name == "ATTACHMENTS" else "references"] = entries
        elif name == "REVISIONS":
            for t in tabs:
                hdr = [h.lower() for h in t.rows[0]] if t.rows else []
                for r in t.rows[1:]:
                    row = dict(zip(hdr, r))
                    if row.get("date") or row.get("action"):
                        policy["revision_history"].append(
                            {"action": row.get("action"), "date": iso(row.get("date", "")),
                             "programs": row.get("program(s)") or row.get("programs")})
        elif name == "GLOSSARY":
            defs = []                                  # [term, definition, first page, last page]
            for t in tabs:
                for r in t.rows:
                    # the header row, repeated on every page the table runs onto; a row continued
                    # from the previous page comes after it and belongs to the last term before it
                    if len(r) < 2 or glossary_header(r):
                        continue
                    term, d = r[0], " ".join(c for c in r[1:] if c)
                    if not term and defs:              # row continued from the previous page
                        defs[-1][1] += " " + d
                        defs[-1][3] = t.page
                    elif term:
                        defs.append([term, d, t.page, t.page])
            chunks += [definition_piece(policy, term, d, (p0, p1)) for term, d, p0, p1 in defs]

    refs_text = " ".join(policy["references"])
    all_text = refs_text + " " + " ".join(c["text"] for c in chunks if c["kind"] != "definition")
    policy["apls_cited"] = sorted(set(APL.findall(all_text)))
    policy["policies_cited"] = sorted(set(POLICY_ID.findall(all_text)) - {policy["policy"]})
    policy["n_chunks"] = len(chunks)

    clause_words = sum(c["words"] for c in chunks if c["kind"] in ("clause", "table"))
    diag["body_words"], diag["chunk_words"] = body_words, clause_words
    diag["coverage"] = round(clause_words / body_words, 3) if body_words else None
    if not any(n in BODY for _, n in sections):
        diag["warnings"].append("no POLICY/PROCEDURE section")
    return policy, chunks, diag


# ---------------------------------------------------------------- CLI

def show(policy: dict, chunks: list[dict]):
    print(f"# {policy['policy']} – {policy['title']}")
    print(f"revised {policy['revised']} | applies {policy['applies']} | pages {policy['pages']}")
    print(f"purpose: {policy['purpose']}")
    print(f"APLs: {policy['apls_cited']} | policies: {policy['policies_cited']}")
    print(f"revisions: {[(r['action'], r['date']) for r in policy['revision_history']]}\n")
    for c in chunks:
        print(f"---- {c['id']}  [{c['kind']}, p{c['page_start']}-{c['page_end']}, {c['words']} words]")
        print(c["text"][:900] + (" …" if len(c["text"]) > 900 else ""))


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().rstrip(".").lower()


def merge_definitions(chunks: list[dict]) -> tuple[list[dict], list[dict]]:
    """Take glossary entries out of the evidence pieces and merge identical ones across policies.

    Definitions are not evidence of compliance and the same terms recur in almost every
    glossary, so they would crowd clause search. They are kept apart, one entry per distinct
    (term, wording), listing every policy that uses it, to explain clauses' defined terms later.
    """
    evidence, groups = [], {}
    for c in chunks:
        if c["kind"] != "definition":
            evidence.append(c)
            continue
        term, _, d = c["text"].partition(": ")
        key = (_norm(term), _norm(d))
        g = groups.setdefault(key, {"term": term.strip(), "definition": d.strip(), "used_by": [],
                                    "apls_cited": set()})
        g["used_by"].append({"policy": c["policy"], "page_start": c["page_start"], "page_end": c["page_end"]})
        g["apls_cited"].update(c["apls_cited"])
    variants = collections.Counter(k[0] for k in groups)
    # ids are numbered per slug, not per term: terms that differ only in punctuation or spacing
    # ("Board Certification/ Certified", "Board Certification/Certified") share a slug, and a
    # shared id would hand one policy another policy's wording
    slug = {k: re.sub(r"[^a-z0-9]+", "-", k[0]).strip("-") for k in groups}
    per_slug = collections.Counter(slug.values())
    seen = collections.Counter()
    defs = []
    # wordings of a term used equally often are ordered by their text, so ids do not depend on
    # the order the pieces came in
    for k, g in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[1]["used_by"]), kv[0][1])):
        s = slug[k]
        seen[s] += 1
        defs.append({"id": f"DEF:{s}" + (f"#{seen[s]}" if per_slug[s] > 1 else ""),
                     "kind": "definition", **g, "apls_cited": sorted(g["apls_cited"]),
                     "n_policies": len(g["used_by"]), "wordings_of_term": variants[k[0]]})
    return evidence, defs


def expand_definitions(defs: list[dict], drop: str | None = None) -> list[dict]:
    """Merged glossary entries back into per-policy pieces (minus one policy), for merge_definitions."""
    out = []
    for d in defs:
        for u in d["used_by"]:
            if u["policy"] == drop:
                continue
            out.append({"kind": "definition", "policy": u["policy"], "text": f"{d['term']}: {d['definition']}",
                        "page_start": u["page_start"], "page_end": u["page_end"],
                        "apls_cited": d.get("apls_cited") or []})
    return out


def defines_of(defs: list[dict]) -> dict[str, list[str]]:
    """policy -> the ids of the glossary entries it defines, for each policy row's "defines"."""
    out = collections.defaultdict(list)
    for d in defs:
        for u in d["used_by"]:
            out[u["policy"]].append(d["id"])
    return dict(out)


def applies_medi_cal(path: Path) -> bool | None:
    """Fast look at page 1's 'Applicable to' boxes: True/False, or None if no boxes were found."""
    with pymupdf.open(path) as doc:
        text = re.sub(r"\s+", " ", doc[0].get_text())
    if not re.search(r"[☒☑☐]", text):
        return None
    return bool(re.search(r"[☒☑]\s*Medi-Cal", text))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="folder of P&P PDFs (searched recursively)")
    ap.add_argument("--out", default="data/policies")
    ap.add_argument("--scope", choices=["medi-cal", "all"], default="medi-cal")
    ap.add_argument("--show", help="print one policy's pieces, e.g. GG.1354, and write nothing")
    a = ap.parse_args()

    pdfs = sorted(Path(a.src).rglob("*.pdf"))
    if a.show:
        pdfs = [p for p in pdfs if p.stem.startswith(a.show + "_") or p.stem == a.show]
        for p in pdfs:
            pol, ch, dg = split_policy(p)
            show(pol, ch)
            print("\ndiagnostics:", json.dumps({k: v for k, v in dg.items()}, indent=1, ensure_ascii=False)[:3000])
        return 0

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    policies, all_chunks, report = [], [], {}
    skipped = 0
    for p in pdfs:
        if a.scope == "medi-cal" and applies_medi_cal(p) is False:
            skipped += 1
            continue
        pol, ch, dg = split_policy(p)
        if a.scope == "medi-cal" and not pol["in_scope"]:
            skipped += 1
            continue
        policies.append(pol)
        all_chunks += ch
        report[pol["policy"]] = dg
        if len(policies) % 25 == 0:
            print(f"  ... {len(policies)} policies split", file=sys.stderr, flush=True)
    all_chunks, defs = merge_definitions(all_chunks)
    defines = defines_of(defs)
    for pol in policies:
        pol["defines"] = defines.get(pol["policy"], [])
    write_jsonl(out / "policies.jsonl", policies)
    write_jsonl(out / "chunks.jsonl", all_chunks)
    write_jsonl(out / "definitions.jsonl", defs)
    tables = {k: d.pop("tables") for k, d in report.items() if d.get("tables")}
    (out / "split_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "tables.json").write_text(json.dumps(tables, indent=1, ensure_ascii=False), encoding="utf-8")

    kinds = collections.Counter(c["kind"] for c in all_chunks)
    print(f"definitions: {sum(d['n_policies'] for d in defs)} glossary entries -> {len(defs)} distinct "
          f"({sum(d['wordings_of_term'] > 1 for d in defs)} are alternative wordings of a term)")
    cov = [d["coverage"] for d in report.values() if d["coverage"] is not None]
    words = sorted(c["words"] for c in all_chunks if c["kind"] == "clause")
    print(f"{len(policies)} policies ({a.scope}; {skipped} out of scope skipped) -> "
          f"{len(all_chunks)} pieces {dict(kinds)}")
    print(f"clause words: median {words[len(words)//2]}, p90 {words[int(len(words)*.9)]}, max {words[-1]}")
    print(f"coverage of body text: min {min(cov)}, policies under 0.98: {sum(c < 0.98 for c in cov)}")
    print(f"rejected markers: {sum(len(d['rejected_markers']) for d in report.values())} | "
          f"duplicate labels: {sum(len(d['duplicate_labels']) for d in report.values())} | "
          f"long clauses split: {sum(d['long_clauses'] for d in report.values())}")
    warn = {k: d["warnings"] for k, d in report.items() if d["warnings"]}
    print(f"policies with warnings: {len(warn)}")
    for k, w in list(warn.items())[:20]:
        print(f"  {k}: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
