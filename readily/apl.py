"""Reads an All Plan Letter (APL) and finds, for each questionnaire question, the
passage it was written from. Local and free.

Why: DHCS writes each questionnaire item from APL sentences and cites the pages
("Reference: APL 25-008, pages 6-7"). Most questions copy the APL word for word,
but some point to things they do not include ("the 12 listed hospice care
services"), and the APL's heading and surrounding sentences show how the parts
of a question relate ("...; therefore, MCPs adhere to..."). The passage is given
to Reed only to explain the question; it is never judged against.

What is attached per question:
  - heading: the APL section the passage sits in (e.g. "V. ... > E. Utilization Review")
  - passage: the paragraph(s) whose sentences the question copies. A long
    paragraph is cut to the copied sentences plus one sentence either side.
  - list: when the copied text introduces a numbered list ("the following:",
    "listed below") the whole list, across page breaks.
Footnotes, page headers and footnote markers are dropped.

    python readily/apl.py "C:/.../APL25-008.pdf"          # parse + match all questions, print a summary
    python readily/apl.py "C:/.../APL25-008.pdf" --show 25 55
"""
from __future__ import annotations

import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "questionnaire" / "questions.json"
OUT_DIR = ROOT / "data" / "apl"

BODY_SIZE = 12.0          # body and headings; footnotes are 11pt, markers 7-8pt
HEADER_Y = 50             # "APL 25-008 / Page N" sits above this
PARA_GAP = 18             # body lines are ~15pt apart; a bigger gap starts a paragraph
ITEM = re.compile(r"^(\d{1,2}|[a-z])\)(\s|$)")
LONG_PARA = 120           # words: longer paragraphs are cut to the copied sentences
MATCH_MIN = 0.6           # share of a sentence's words found in the question
WORD = re.compile(r"[a-z0-9]{3,}")
MIN_WORDS = 4           # shorter sentences ("3) The effective date.") match by chance
# Words found all over the APL say nothing about which sentence a question copies.
STOP = set("the and for that with are from this these their any all not was has have been such which its per "
           "may must shall will can mcp mcps member members hospice provider providers care services service "
           "does state include p&p apl".split())


def words(s: str) -> set[str]:
    return set(WORD.findall(s.lower().replace("’", "'"))) - STOP


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.;?:])\s+(?=[A-Z(0-9])", text) if s.strip()]


# ---------------------------------------------------------------- parsing

def parse(pdf: str | Path) -> dict:
    """-> {"id", "title", "date", "pages", "blocks": [{kind, text, pages, heading}], "footnotes"}
    kind: heading | para | item. Paragraphs that run over a page break are joined."""
    import pymupdf
    doc = pymupdf.open(stream=Path(pdf).read_bytes(), filetype="pdf")  # read into memory: no open file left behind
    lines = []   # (page, y, bold, text, is_item)
    footnotes, fn_cur = {}, None
    for pno, page in enumerate(doc, 1):
        for b in page.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                spans = [s for s in ln["spans"] if s["text"].strip()]
                if not spans:
                    continue
                y = ln["bbox"][1]
                if y < HEADER_Y:
                    continue
                if all(s["size"] < BODY_SIZE - 0.5 for s in spans):   # footnote text
                    for s in spans:
                        if s["size"] < 8.5 and s["text"].strip().isdigit():
                            fn_cur = s["text"].strip()
                            footnotes[fn_cur] = ""
                        elif fn_cur:
                            footnotes[fn_cur] = (footnotes[fn_cur] + " " + s["text"].strip()).strip()
                    continue
                body = [s for s in spans if s["size"] >= BODY_SIZE - 0.5]   # drop superscript markers
                text = " ".join(s["text"].strip() for s in body)
                bold = all("Bold" in s["font"] for s in body)
                lines.append((pno, y, bold, text, bool(ITEM.match(body[0]["text"].strip()))))

    blocks, prev = [], None
    for pno, y, bold, text, is_item in lines:
        if bold:
            blocks.append({"kind": "heading", "text": text, "pages": [pno]})
            prev = None
            continue
        new_page = prev is not None and pno != prev[0]
        gap = (y - prev[1]) if prev and not new_page else 0
        cur = blocks[-1] if blocks else None
        cont = (cur and cur["kind"] != "heading" and not is_item and prev is not None
                and (gap <= PARA_GAP if not new_page
                     else not re.search(r"[.:;?]$", cur["text"])))   # runs over the page break
        if cont:
            cur["text"] += " " + text
            if pno not in cur["pages"]:
                cur["pages"].append(pno)
        else:
            blocks.append({"kind": "item" if is_item else "para", "text": text, "pages": [pno]})
        prev = (pno, y)

    # Heading path: roman numerals (I.) are level 1, letters (A.) level 2.
    path = []
    for b in blocks:
        if b["kind"] == "heading":
            lvl = 1 if re.match(r"^[IVX]+\.\s", b["text"]) else 2 if re.match(r"^[A-Z]\.\s", b["text"]) else 0
            path = ([] if lvl <= 1 else path[:1]) + [b["text"]] if lvl else [b["text"]]
        b["heading"] = " > ".join(path)
        b["text"] = re.sub(r"\s+", " ", b["text"]).strip()

    first = doc[0].get_text()
    m_id = re.search(r"ALL PLAN LETTER\s+(\d{2}-\d{3})", first)
    m_date = re.search(r"DATE:\s*(\w+ \d{1,2}, \d{4})", first)
    m_subj = re.search(r"SUBJECT:\s*(.+)", first)
    return {"id": f"APL {m_id.group(1)}" if m_id else Path(pdf).stem,
            "title": m_subj.group(1).strip().title() if m_subj else "",
            "date": m_date.group(1) if m_date else "", "pages": len(doc),
            "blocks": blocks, "footnotes": footnotes}


# ---------------------------------------------------------------- matching

def ref_pages(reference: str) -> list[int]:
    nums = [int(x) for x in re.findall(r"\d+", reference.split("page")[-1])]
    return list(range(nums[0], nums[-1] + 1)) if nums else []


def passage_for(apl: dict, question: str, pages: list[int]) -> dict:
    """The APL text a question was written from: matched sentences, their paragraph(s),
    heading, and any list they introduce."""
    qw = words(question)
    blocks = apl["blocks"]
    on_pages = lambda b: set(b["pages"]) & set(pages)
    scored = []   # (block index, sentence, score)
    for i, b in enumerate(blocks):
        if b["kind"] == "heading" or not on_pages(b):
            continue
        for s in sentences(b["text"]):
            sw = words(s)
            if len(sw) >= MIN_WORDS:
                # a long sentence the whole question copies, or a question that copies the whole sentence
                scored.append((i, s, len(sw & qw) / min(len(sw), max(1, len(qw)))))
    hit = [x for x in scored if x[2] >= MATCH_MIN]
    if hit:   # keep the run of adjacent blocks around the best match; a far-off chance match is dropped
        per = {}
        for i, _, sc in hit:
            per[i] = per.get(i, 0) + sc
        keep = {max(per, key=per.get)}
        grew = True
        while grew:
            grew = False
            for i in per:
                if i not in keep and (i - 1 in keep or i + 1 in keep):
                    keep.add(i)
                    grew = True
        hit = [x for x in hit if x[0] in keep]
    section = None
    if not hit:   # "the five listed services not covered": the question names a section heading
        heads = [(len(words(b["text"]) & qw) / max(1, len(words(b["text"]))), i)
                 for i, b in enumerate(blocks) if b["kind"] == "heading" and on_pages(b) or
                 (b["kind"] == "heading" and i + 1 < len(blocks) and on_pages(blocks[i + 1]))]
        heads = [h for h in heads if h[0] >= 0.75]
        if heads:
            section = max(heads)[1]
    weak = not hit and section is None
    if weak and scored:
        hit = [max(scored, key=lambda x: x[2])]
    if not hit and section is None:
        return {"found": False}

    if section is not None:   # the whole section, up to the next heading
        idx, j = [], section + 1
        while j < len(blocks) and blocks[j]["kind"] != "heading":
            idx.append(j)
            j += 1
        hit = [(i, None, 1.0) for i in idx]
    idx = sorted({i for i, _, _ in hit})
    parts, lst = [], []
    for i in range(idx[0], idx[-1] + 1):
        b = blocks[i]
        if b["kind"] == "heading":
            continue
        if b["kind"] == "item" and section is not None:
            lst.append(b["text"])
            continue
        ss = sentences(b["text"])
        if section is None and len(b["text"].split()) > LONG_PARA:
            keep = [k for k, s in enumerate(ss) if any(s == h[1] for h in hit if h[0] == i)]
            if keep:
                lo, hi = max(0, keep[0] - 1), min(len(ss), keep[-1] + 2)
                ss = (["…"] if lo else []) + ss[lo:hi] + (["…"] if hi < len(ss) else [])
            else:
                continue
        parts.append(" ".join(ss))

    # A list introduced by the matched text ("the following:", "listed below"): the items after it.
    last = blocks[idx[-1]]
    if section is None and (re.search(r"(following|below)\s*:?\s*$|:\s*$", last["text"])
                            or re.search(r"\blisted\b", question, re.I)):
        j = idx[-1] + 1
        if (j + 1 < len(blocks) and blocks[j]["kind"] == "para" and blocks[j + 1]["kind"] == "item"
                and re.search(r"\bfollowing\b", last["text"])):
            j += 1   # the list is printed after one more paragraph (APL 25-008 p11)
        while j < len(blocks) and blocks[j]["kind"] == "item":
            lst.append(blocks[j]["text"])
            j += 1
    if section is not None:
        idx = [section] + idx
    pgs = sorted({p for i in idx for p in blocks[i]["pages"]})
    return {"found": True, "weak_match": weak, "by_heading": section is not None,
            "heading": blocks[idx[0]]["heading"], "pages": pgs, "passage": "\n".join(parts),
            "list": lst, "match": round(max(x[2] for x in hit), 2)}


def match_all(apl: dict, questions: list[dict]) -> dict:
    """question number -> passage, for questions whose reference names this APL."""
    out = {}
    for q in questions:
        ref = str(q.get("reference") or "")
        if apl["id"].replace(" ", "") not in ref.replace(" ", ""):
            continue
        p = passage_for(apl, q["text"], ref_pages(ref))
        out[str(q["n"])] = {"reference": ref, **p}
    return out


def load(apl_id: str = "APL 25-008") -> dict:
    """Saved passages for one APL: question number (str) -> passage dict."""
    f = OUT_DIR / f"{apl_id.replace(' ', '')}.passages.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--show", nargs="*", type=int, default=[])
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    apl = parse(a.pdf)
    qs = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    m = match_all(apl, qs)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    key = apl["id"].replace(" ", "")
    (OUT_DIR / f"{key}.json").write_text(json.dumps(apl, indent=1, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / f"{key}.passages.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{apl['id']} ({apl['date']}): {apl['pages']} pages, {len(apl['blocks'])} blocks, "
          f"{len(apl['footnotes'])} footnotes")
    weak = [n for n, p in m.items() if p.get("weak_match")]
    lists = [n for n, p in m.items() if p.get("list")]
    print(f"{len(m)} questions matched; weak matches: {weak or 'none'}; with a list: {lists}")
    for n in a.show:
        p = m.get(str(n), {})
        print(f"\n### Q{n} ({p.get('reference')}) match={p.get('match')} pages={p.get('pages')}\n"
              f"heading: {p.get('heading')}\n{p.get('passage')}")
        for it in p.get("list", []):
            print("   ", it)


if __name__ == "__main__":
    main()
