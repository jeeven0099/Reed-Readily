"""Does the search over the databases (search_pg.PgSearcher) return what the search over the
files (search.Searcher) does, for the requests the app makes? No API calls.

For every questionnaire question, ECM rule and retrieval eval question, it makes the judge's
searches on both and compares them clause by clause:
  first   search(k=8, aliases, program, link=True), then read_whole (what Reed reads first)
  look    a second look in one policy: search(k=LOOK_IN_CLAUSES + 5, policies=[pol],
          neighbours=False), for each of the first search's top 3 policies
  defs    definitions(text, aliases) (the definitions found by what they say)
A difference is reported with whether it comes from tied scores: two clauses whose file
scores are equal may come in either order, as numpy's sort does not keep ties in order
while the database breaks them by clause.

    python readily/search_parity.py --dsn "<main>" [--search-dsn "<vector database>"] [--out report.json]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import search_pg  # noqa: E402
from search import READ_WHOLE_WORDS, Searcher  # noqa: E402
from verdict import LOOK_IN_CLAUSES  # noqa: E402

QUESTIONS = Path("data/questionnaire/questions.json")
RULES = Path("data/ecm/requirements_jan2026.json")
EVAL_SETS = [Path("data/eval/hospice_retrieval.json"), Path("data/eval/ecm_retrieval.json")]
LOOKS = 3    # policies given a second look per request


def requests() -> list[dict]:
    out = [{"name": f"questionnaire.Q{q['n']}", "text": q["text"], "aliases": (), "program": None}
           for q in json.loads(QUESTIONS.read_text(encoding="utf-8"))]
    out += [{"name": f"ecm.{r['id']}", "text": r["question"], "aliases": tuple(r.get("aliases") or ()),
             "program": "ECM"} for r in json.loads(RULES.read_text(encoding="utf-8"))]
    for path in EVAL_SETS:
        ev = json.loads(path.read_text(encoding="utf-8"))
        out += [{"name": f"{path.stem}.{q['q']}", "text": q["text"], "aliases": tuple(q.get("aliases") or ()),
                 "program": ev.get("program")} for q in ev["questions"]]
    return out


def key(h: dict) -> tuple:
    return (h["id"], h.get("how"), h.get("via"),
            tuple(m["id"] if isinstance(m, dict) else m for m in h.get("members") or []))


def tied(file_hits: list[dict], pg_hits: list[dict]) -> bool:
    """The two lists hold the same clauses, and every clause out of place sits among clauses
    with the same file score (equal to 1e-9)."""
    if sorted(map(key, file_hits)) != sorted(map(key, pg_hits)):
        return False
    score = {key(h): h.get("score") for h in file_hits}
    for a, b in zip(file_hits, pg_hits):
        if key(a) != key(b) and (score[key(a)] is None or score[key(b)] is None
                                 or abs(score[key(a)] - score[key(b)]) > 1e-9):
            return False
    return True


def compare(name: str, step: str, f: list[dict], p: list[dict], diffs: list) -> bool:
    if [key(h) for h in f] == [key(h) for h in p] and [h["text"] for h in f] == [h["text"] for h in p]:
        return True
    first = next((i for i, (a, b) in enumerate(zip(f, p)) if key(a) != key(b)), min(len(f), len(p)))
    diffs.append({"request": name, "step": step, "tie": tied(f, p), "first_difference_at": first,
                  "file": [h["id"] for h in f], "pg": [h["id"] for h in p]})
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="data/index")
    ap.add_argument("--data", default="data/policies")
    ap.add_argument("--out", help="write every difference here (JSON)")
    search_pg.add_args(ap)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.dsn:
        ap.error("--dsn is required: the parity is between the files and a database")
    t = time.time()
    fs = Searcher(a.index, a.data)
    ps = search_pg.open_searcher(a)
    print(f"loaded both in {time.time() - t:.0f} s")

    reqs = requests()
    counts = {s: [0, 0] for s in ("first", "first.read", "look", "defs")}   # same, different
    diffs: list[dict] = []
    t = time.time()
    for r in reqs:
        kw = dict(aliases=r["aliases"], program=r["program"], link=True)
        f, p = fs.search(r["text"], k=8, **kw), ps.search(r["text"], k=8, **kw)
        counts["first"][not compare(r["name"], "first", f, p, diffs)] += 1
        fr, pr = fs.read_whole(f, READ_WHOLE_WORDS), ps.read_whole(p, READ_WHOLE_WORDS)
        counts["first.read"][not compare(r["name"], "first.read", fr, pr, diffs)] += 1
        for pol in list(dict.fromkeys(h["policy"] for h in f))[:LOOKS]:
            lk = dict(aliases=r["aliases"], policies=[pol], neighbours=False)
            same = compare(r["name"], f"look.{pol}", fs.search(r["text"], k=LOOK_IN_CLAUSES + 5, **lk),
                           ps.search(r["text"], k=LOOK_IN_CLAUSES + 5, **lk), diffs)
            counts["look"][not same] += 1
        fd, pd = fs.definitions(r["text"], aliases=r["aliases"]), ps.definitions(r["text"], aliases=r["aliases"])
        same = [(d["term"], d["definition"]) for d in fd] == [(d["term"], d["definition"]) for d in pd]
        if not same:
            diffs.append({"request": r["name"], "step": "defs", "tie": False,
                          "file": [d["id"] for d in fd], "pg": [d["id"] for d in pd]})
        counts["defs"][not same] += 1
    print(f"{len(reqs)} requests in {time.time() - t:.0f} s")
    for s, (same, diff) in counts.items():
        ties = sum(1 for d in diffs if d["step"].split(".")[0] == s.split(".")[0]
                   and (d["step"] == s or (s == "look" and d["step"].startswith("look."))) and d["tie"])
        print(f"  {s:11} same {same:4}   different {diff:3}" + (f"   (of which tied scores only: {ties})" if diff else ""))
    for d in diffs:
        if not d["tie"]:
            print(f"\n{d['request']} {d['step']} (first difference at {d.get('first_difference_at')})")
            print(f"  file: {d['file']}\n  pg:   {d['pg']}")
    if a.out:
        Path(a.out).write_text(json.dumps(diffs, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
