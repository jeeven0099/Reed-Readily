"""Builds a second set of search units from the split clauses: whole items and
overlapping windows. Local, free.

    python readily/make_windows.py [--data data/policies] [--out data/policies.windows]
                                   [--size 400] [--overlap 200]

A lettered item (II.A, III.F, ...) of `size` words or fewer becomes one unit: the
whole item, with every numbered sub-item, list and table in it. A longer item is
covered by windows of up to `size` words; each window starts `size - overlap`
words after the previous one, so neighbouring windows share about `overlap`
words, until the whole item is covered. Windows break at sentence ends, never
inside a sentence. Text outside lettered items (a section with no letters) is
treated the same way.

Each unit keeps the ids, pages and text of the clauses it is made of
("members"), so a quote can still be traced to its sub-item and page. A unit
that is exactly one existing clause keeps that clause's search text, so
build_index.py reuses its embedding.

Writes chunks.jsonl, policies.jsonl and definitions.jsonl (the last two copied)
for build_index.py and search.py (--data / --index).
"""
import argparse, json, re, shutil, sys
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_index import read_jsonl  # noqa: E402

# a sentence ends at a full stop after a real word (not a list marker like "a." or
# "iii."); sub-items and table rows are already on their own lines
SENT = re.compile(r"(?<=[A-Za-z0-9)\]]{2}[a-z0-9)\]]\.)\s+(?=[A-Z(])")
MARKER = re.compile(r"^\(?([a-zA-Z]{1,4}|[0-9]{1,3})[.)]$")


def item_of(label: str) -> str:
    """II.F.3.¶1(table)#3 -> II.F ; II.A -> II.A ; I -> I"""
    comps = label.split("#")[0].split(".")
    return ".".join(comps[:2])


def heading_lines(c: dict) -> list[str]:
    """The lead-in lines above a clause in its search text (after title and section)."""
    ctx = c["context_text"]
    ctx = ctx[: len(ctx) - len(c["text"])] if ctx.endswith(c["text"]) else ctx
    return [l for l in ctx.split("\n")[2:] if l.strip()]


def item_heading(members: list[dict], item: str) -> str:
    """The item's own lead-in line (e.g. "F Notification and Validation Requirements")
    if the split put one in the members' search text."""
    tail = item.split(".", 1)[-1]
    for c in members:
        for l in heading_lines(c):
            if l.split(" ", 1)[0] == tail:
                return f"{item} {l.split(' ', 1)[1] if ' ' in l else ''}".strip()
    return ""


def segments(members: list[dict]) -> list[tuple[int, str]]:
    """(member index, sentence) for every sentence of every member, in order."""
    out = []
    for k, c in enumerate(members):
        carry = ""
        for line in c["text"].strip().split("\n"):
            for s in SENT.split(line.strip()):
                s = s.strip()
                if not s:
                    continue
                if MARKER.match(s):          # a bare list marker joins what follows it
                    carry = (carry + " " + s).strip()
                    continue
                out.append((k, (carry + " " + s).strip()))
                carry = ""
        if carry:
            out.append((k, carry))
    return out


def windows(segs, size: int, overlap: int) -> list[tuple[int, int]]:
    """[start, end) sentence ranges: up to `size` words each, the next starting
    where the last ~`overlap` words of the previous one begin."""
    w = [len(s.split()) for _, s in segs]
    out, start = [], 0
    while start < len(segs):
        end, total = start, 0
        while end < len(segs) and (total + w[end] <= size or end == start):
            total += w[end]
            end += 1
        out.append((start, end))
        if end >= len(segs):
            break
        # next start: the earliest sentence after `start` from which the rest of
        # this window is at most `overlap` words
        nxt, tail = end, 0
        while nxt - 1 > start and tail + w[nxt - 1] <= overlap:
            nxt -= 1
            tail += w[nxt]
        start = nxt if nxt > start else end
    return out


def join(segs, members) -> str:
    text, last = [], None
    for k, s in segs:
        if last is not None:
            text.append("\n" if k != last else " ")
        text.append(s)
        last = k
    return "".join(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/policies")
    ap.add_argument("--out", default="data/policies.windows")
    ap.add_argument("--size", type=int, default=400)
    ap.add_argument("--overlap", type=int, default=200)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    src, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    chunks = list(read_jsonl(src / "chunks.jsonl"))
    policies = {p["policy"]: p for p in read_jsonl(src / "policies.jsonl")}

    groups = OrderedDict()    # (policy, section, item) -> members, in document order
    for c in chunks:
        groups.setdefault((c["policy"], c["section"], item_of(c["label"])), []).append(c)

    units, n_win, n_whole, n_same = [], 0, 0, 0
    for (pol, section, item), mem in groups.items():
        words = sum(c["words"] for c in mem)
        head = f"{pol} – {policies[pol].get('title', '')}\n{section.title()}"
        base = {"policy": pol, "section": section, "label": item}
        if words <= a.size:
            n_whole += 1
            if len(mem) == 1:
                n_same += 1
                c = mem[0]
                units.append({**c, "label": item, "id": f"{pol}:{item}" if c["label"] != item else c["id"],
                              "kind": "item", "members": [c["id"]],
                              "member_pages": [[c["page_start"], c["page_end"]]]})
                continue
            spans = [(0, len(segments(mem)))]
        else:
            spans = windows(segments(mem), a.size, a.overlap)
        segs = segments(mem)
        ihead = item_heading(mem, item)
        own_lead = [l for l in heading_lines(mem[0]) if l.split(" ", 1)[0] != item.split(".", 1)[-1]
                    and not l.split(" ", 1)[0].startswith(item.split(".", 1)[-1] + ".")]
        for w, (s0, s1) in enumerate(spans, 1):
            part = segs[s0:s1]
            ks = sorted({k for k, _ in part})
            text = join(part, mem)
            ctx = [head] + own_lead
            own_text = mem[0]["label"] == item    # the item's lead-in is its first member
            if ihead and not own_text:
                ctx.append(ihead)
            if own_text and s0 > 0:
                first = mem[0]["text"].strip().split("\n")[0]
                ctx.append(f"(continued) {item} " + " ".join(first.split()[:30]) + " …")
            if s0 > 0:   # a window that starts inside a sub-item: that sub-item's lead-ins
                tail = item.split(".", 1)[-1] + "."
                ctx += [l for l in heading_lines(mem[ks[0]]) if l.split(" ", 1)[0].startswith(tail)]
            uid = f"{pol}:{item}" + (f"~w{w}" if len(spans) > 1 else "")
            units.append({
                "id": uid, **base, "kind": "window" if len(spans) > 1 else "item",
                "text": text, "context_text": "\n".join(ctx) + "\n" + text,
                "page_start": min(mem[k]["page_start"] for k in ks),
                "page_end": max(mem[k]["page_end"] for k in ks),
                "page_map": [[0, mem[ks[0]]["page_start"]]],
                "words": len(text.split()),
                "policies_cited": sorted({p for k in ks for p in mem[k].get("policies_cited", [])}),
                "apls_cited": sorted({p for k in ks for p in mem[k].get("apls_cited", [])}),
                "members": [mem[k]["id"] for k in ks],
                "member_pages": [[mem[k]["page_start"], mem[k]["page_end"]] for k in ks],
                "window": [w, len(spans)] if len(spans) > 1 else None,
            })
            n_win += len(spans) > 1
    with open(out / "chunks.jsonl", "w", encoding="utf-8") as f:
        for u in units:
            f.write(json.dumps(u, ensure_ascii=False) + "\n")
    for name in ("policies.jsonl", "definitions.jsonl"):
        shutil.copy(src / name, out / name)
    big = sum(1 for (p, s, i), m in groups.items() if sum(c["words"] for c in m) > a.size)
    print(f"{len(chunks)} clauses -> {len(units)} units: {n_whole} whole items "
          f"({n_same} identical to an existing clause), {big} long items cut into {n_win} windows "
          f"of up to {a.size} words with ~{a.overlap} overlap")
    ws = sorted(u["words"] for u in units)
    print(f"unit words: median {ws[len(ws) // 2]}, 90% {ws[int(.9 * len(ws))]}, max {ws[-1]}")


if __name__ == "__main__":
    main()
