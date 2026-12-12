"""Sentence register for each updated Guide part.

Slices the structured Guide (data/ecm/guide_structure.json, built by guide_structure.py)
into the units listed in ecm_updates.UNITS. Each unit gets the exact list of sentence ids
(p103.s07, p63.t1.r04 for table rows, fn73 for footnotes) that extraction must account for.
"""
from __future__ import annotations

import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ecm_updates import UNITS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "data/ecm/guide_structure.json"
OUT = ROOT / "data/ecm/unit_registers.json"


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("|", " ").lower()
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    s = re.sub(r"\b([a-z]{2,})\d{1,3}\b", r"\1", s)  # footnote markers glued to words: "plan6"
    return re.sub(r"\s+", " ", s).strip()


def shingles(text: str, n: int = 4) -> set:
    w = norm(text).split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def assign(nodes, units):
    """Give each Guide node to the unit whose text shares most of its 4-word runs (at least half)."""
    owner = {}
    for u in units.values():
        sh = shingles(re.sub(r"\[p\d+\]", " ", u["text"]))
        p0, p1 = u["pages"]
        for i, n in enumerate(nodes):
            if n["type"] == "footnote" or not n["pages"] or not (p0 <= max(n["pages"]) and min(n["pages"]) <= p1):
                continue
            ntext = " ".join(x["text"] for x in n["sentences"])
            ns = shingles(ntext)
            if len(norm(ntext).split()) < 4:  # short list items ("FQHCs;"): whole text must appear
                score = 1.0 if f" {norm(ntext)} " in f" {norm(u['text'])} " else 0.0
            else:
                score = len(ns & sh) / len(ns)
            if score >= (0.3 if n["type"] == "table" else 0.5) and score > owner.get(i, ("", 0))[1]:
                owner[i] = (u["id"], score)
    return owner


def build():
    g = json.loads(GUIDE.read_text(encoding="utf-8"))
    nodes = g["nodes"]
    fns = {str(k): v for k, v in g["footnotes"].items()}
    units = {u["id"]: u for u in json.loads((ROOT / "data/ecm/updated_units.json").read_text(encoding="utf-8"))}
    owner = assign(nodes, units)
    out = []
    for uid, title, _start, _end, policy, note in UNITS:
        part = [n for i, n in enumerate(nodes) if owner.get(i, ("",))[0] == uid]
        sents, fn_used = [], []
        for n in part:
            for s in n["sentences"]:
                sents.append(dict(id=s["id"], page=s["page"], kind=n["type"],
                                  heading=" > ".join(n["heading_path"][-2:]), text=s["text"],
                                  links=s.get("links", [])))
                fn_used += [str(f) for f in s.get("footnotes", [])]
        for f in dict.fromkeys(fn_used):
            if f in fns:
                for s in fns[f]["sentences"]:
                    sents.append(dict(id=s["id"], page=s["page"], kind="footnote", heading=f"footnote {f}",
                                      text=s["text"], links=s.get("links", [])))
        upd = sum(1 for n in part if n["updated"])
        reg = norm(" ".join(x["text"] for x in sents))
        ush = shingles(re.sub(r"\[p\d+\]", " ", units[uid]["text"]))
        covered = len(ush & shingles(reg)) / len(ush)
        unit_words = norm(re.sub(r"\[p\d+\]", " ", units[uid]["text"])).split()
        missing = [w for w in dict.fromkeys(unit_words) if w not in set(reg.split())]
        out.append(dict(id=uid, covered=round(covered, 3), missing_words=missing[:15], title=title, likely_policy=policy, note=note,
                        pages=sorted({s["page"] for s in sents}), nodes=len(part), updated_nodes=upd,
                        words=sum(len(s["text"].split()) for s in sents), sentences=sents))
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for u in build():
        print(f"{u['id']:17} p{u['pages'][0]}-{u['pages'][-1]:<4} sentences {len(u['sentences']):3}  words {u['words']:5}  "
              f"updated nodes {u['updated_nodes']}/{u['nodes']}  covered {u['covered']:.0%}  missing {u['missing_words'][:8]}")
