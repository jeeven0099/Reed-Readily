"""Cut a parsed Guide (guide_structure.json) into the parts that rules are extracted from.

Three ways to choose what gets checked, matching the Guide-update tab:

  markers   only the text DHCS marked "(Updated <Month YYYY>)"   cheapest, the default
  full      every section of the Guide                          a full sweep
  chosen    the sections Alex ticks in the outline              anything in between

Works from the parser's output alone, so a new Guide needs no hand mapping. A marker's
reach is decided here, not by the parser's inheritance (which would spread a marker on a
section title such as "IV. ECM POPULATIONS OF FOCUS" over 45 pages):

  marker on a heading            to the next heading at the same or a higher level
                                 (a level-1 title: to the next heading of any level)
  marker on a labelled paragraph to the next label or heading ("Provider Contracting: ...")
  marker on a paragraph, table   to the next heading or label
  a figure caption just before a marked part belongs to it

Each part is returned in the shape extract_rules.py reads: id, title, pages, words and its
sentences (id, page, kind, heading, text, links), with the footnotes it cites added at the end.

    python readily/guide_parts.py data/ecm/guide_structure.json --mode markers
    python readily/guide_parts.py data/ecm/guide_structure.json --mode outline
"""
from __future__ import annotations

import argparse, json, re, sys
from pathlib import Path

HEADING, LABEL_LEVEL = "heading", 4


def _is_heading(n: dict, max_level: int = LABEL_LEVEL) -> bool:
    return n["type"] == HEADING and n["level"] <= max_level


def _is_label(n: dict) -> bool:
    return (n["type"] == HEADING and n["level"] == LABEL_LEVEL) or bool(n.get("label"))


def _scope_end(nodes: list[dict], i: int) -> int:
    """Index after the last node a marker on nodes[i] reaches."""
    n = nodes[i]
    for j in range(i + 1, len(nodes)):
        m = nodes[j]
        if m["type"] == "footnote":
            continue
        if n["type"] == HEADING and n["level"] < LABEL_LEVEL:
            stop = _is_heading(m, 3 if n["level"] == 1 else n["level"])
        else:                                  # label, labelled paragraph, paragraph, table
            stop = _is_heading(m) or _is_label(m)
        if stop:
            return j
    return len(nodes)


def _part(nodes: list[dict], idx: list[int], footnotes: dict, pid: str, marker: str | None) -> dict:
    sents, fn_used = [], []
    for i in idx:
        n = nodes[i]
        for s in n["sentences"]:
            sents.append(dict(id=s["id"], page=s["page"], kind=n["type"],
                              heading=" > ".join(n["heading_path"][-2:]), text=s["text"],
                              links=s.get("links", [])))
            fn_used += [str(f) for f in s.get("footnotes", [])]
    for f in dict.fromkeys(fn_used):
        for s in (footnotes.get(f) or {}).get("sentences", []):
            sents.append(dict(id=s["id"], page=s["page"], kind="footnote", heading=f"footnote {f}",
                              text=s["text"], links=s.get("links", [])))
    first = nodes[idx[0]]
    head = first["text"] if first["type"] == HEADING else (first.get("label") or "")
    path = [h for h in first["heading_path"] if not (head and head.startswith(h))]
    title = " > ".join([*path[-2:], head] if head else path[-2:]) or head
    pages = sorted({s["page"] for s in sents if s["kind"] != "footnote"})
    return dict(id=pid, title=title, marker=marker, pages=pages,
                words=sum(len(s["text"].split()) for s in sents), nodes=len(idx), sentences=sents)


def _ids(parts_idx: list[list[int]], nodes: list[dict]) -> list[str]:
    """Readable, stable ids: section numeral + first page + a letter when a page has several."""
    out, seen = [], {}
    for idx in parts_idx:
        n = nodes[idx[0]]
        top = (n["heading_path"] or ["X"])[0]
        app = re.match(r"Appendix\s+([A-Z])\b", top)
        sec = f"App{app.group(1)}" if app else top.split(".")[0].strip()
        sec = sec if re.fullmatch(r"[IVXL]+|App[A-Z]", sec) else re.sub(r"\W+", "", sec)[:10] or "X"
        base = f"{sec}.p{n['pages'][0] if n['pages'] else 0}"
        seen[base] = seen.get(base, 0) + 1
        out.append(base if seen[base] == 1 else f"{base}{chr(96 + seen[base])}")
    return out


def by_markers(guide: dict, marker: str | None = None) -> list[dict]:
    """Parts DHCS marked as changed. marker: only this label (e.g. "Updated January 2026")."""
    nodes, fns = guide["nodes"], {str(k): v for k, v in guide["footnotes"].items()}
    starts = [i for i, n in enumerate(nodes) if n.get("updated_marker") and n["type"] != "footnote"
              and (marker is None or n.get("updated") == marker)]
    spans, taken = [], set()
    for i in starts:
        if i in taken:
            continue
        end = _scope_end(nodes, i)
        # a later marker inside this reach starts its own part
        nxt = next((j for j in starts if i < j < end), end)
        idx = [k for k in range(i, nxt) if nodes[k]["type"] != "footnote"]
        if i > 0 and nodes[i - 1]["type"] == "caption" and i - 1 not in taken:
            idx.insert(0, i - 1)
        taken.update(idx)
        spans.append((idx, nodes[i].get("updated")))
    ids = _ids([s[0] for s in spans], nodes)
    return [_part(nodes, idx, fns, pid, mk) for (idx, mk), pid in zip(spans, ids)]


def outline(guide: dict) -> list[dict]:
    """Headings (levels 1-3) with their reach, size and whether anything inside is marked.
    This is the tree Alex ticks sections from."""
    nodes = guide["nodes"]
    out = []
    for i, n in enumerate(nodes):
        if not _is_heading(n, 3):
            continue
        end = next((j for j in range(i + 1, len(nodes)) if _is_heading(nodes[j], n["level"])), len(nodes))
        body = [nodes[k] for k in range(i, end) if nodes[k]["type"] != "footnote"]
        pages = sorted({p for m in body for p in m["pages"]})
        out.append(dict(id=n["id"], level=n["level"], title=n["text"], start=i, end=end,
                        pages=[pages[0], pages[-1]] if pages else [],
                        words=sum(len(s["text"].split()) for m in body for s in m["sentences"]),
                        marked=sorted({m["updated"] for m in body if m.get("updated_marker") and m.get("updated")})))
    return out


def by_sections(guide: dict, heading_ids: list[str] | None = None, max_words: int = 6000) -> list[dict]:
    """Chosen sections, or with heading_ids=None every section (the full sweep).

    A section is a level-2 heading and everything under it; a level-1 heading's own text
    before its first level-2 heading is a part too. Sections over max_words are cut at
    their level-3 headings so one extraction call stays a sensible size."""
    nodes, fns = guide["nodes"], {str(k): v for k, v in guide["footnotes"].items()}
    tree = outline(guide)
    if heading_ids is None:
        picked = [h for h in tree if h["level"] == 1]
    else:
        want = set(heading_ids)
        picked = [h for h in tree if h["id"] in want]
        # drop a pick already inside another pick
        picked = [h for h in picked if not any(o is not h and o["start"] < h["start"] < o["end"] for o in picked)]
    spans = []

    def cut(lo: int, hi: int, level: int):
        """Split nodes[lo:hi] at headings of `level`; recurse on parts still too big."""
        marks = [k for k in range(lo + 1, hi) if _is_heading(nodes[k], level) and nodes[k]["level"] == level]
        if not marks:
            return [(lo, hi)]
        bounds = [lo, *marks, hi]
        out = []
        for a, b in zip(bounds, bounds[1:]):
            words = sum(len(s["text"].split()) for k in range(a, b) for s in nodes[k]["sentences"])
            out += cut(a, b, level + 1) if words > max_words and level < 3 else [(a, b)]
        return out

    for h in picked:
        lo, hi = h["start"], h["end"]
        words = sum(len(s["text"].split()) for k in range(lo, hi) for s in nodes[k]["sentences"])
        pieces = cut(lo, hi, h["level"] + 1) if (h["level"] == 1 or words > max_words) else [(lo, hi)]
        for a, b in pieces:
            idx = [k for k in range(a, b) if nodes[k]["type"] != "footnote"]
            if any(nodes[k]["type"] != HEADING for k in idx):
                spans.append(idx)
    ids = _ids(spans, nodes)
    return [_part(nodes, idx, fns, pid, None) for idx, pid in zip(spans, ids)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guide", help="guide_structure.json")
    ap.add_argument("--mode", choices=["markers", "full", "outline"], default="markers")
    ap.add_argument("--marker", help='only this marker, e.g. "Updated January 2026"')
    ap.add_argument("--out", help="write the parts here")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    guide = json.loads(Path(a.guide).read_text(encoding="utf-8"))
    if a.mode == "outline":
        for h in outline(guide):
            print(f"{'  ' * (h['level'] - 1)}{h['id']} p{h['pages'][0]}-{h['pages'][-1]} {h['words']:6} words"
                  f"{'  [' + ', '.join(h['marked']) + ']' if h['marked'] else ''}  {h['title'][:70]}")
        return
    parts = by_markers(guide, a.marker) if a.mode == "markers" else by_sections(guide)
    for p in parts:
        print(f"{p['id']:10} p{p['pages'][0]}-{p['pages'][-1]:<4} {p['words']:5} words  {p['title'][:80]}")
    print(f"{len(parts)} parts, {sum(p['words'] for p in parts)} words")
    if a.out:
        Path(a.out).write_text(json.dumps(parts, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
