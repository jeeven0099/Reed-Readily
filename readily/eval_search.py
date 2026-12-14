"""Measure the search on the hand-labelled questionnaire questions. Local, free.

For each labelled question: where does the first correct clause land?
Reports, per search mode, the share of questions answered in the top 1 / 3 / 8,
whether the answer is among what Reed would read (top 8, plus clauses reached
through references), and the mean reciprocal rank. Also shows what Reed would
read for the questions we expect to be gaps.

    python readily/eval_search.py [--set data/eval/hospice_retrieval.json --set ...]
"""
import argparse, json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import search_pg  # noqa: E402
from split_query import load as load_parts  # noqa: E402

# column -> search settings. "pref" columns only for sets that name policies.
MODES = {
    "meaning": dict(mode="meaning", neighbours=False),
    "hybrid": dict(neighbours=False),
    "+nbrs": dict(neighbours=True),
    # whole: Reed reads the largest whole part (<= 400 words) around each found clause
    "+nbrs+whole": dict(neighbours=True, whole=True),
    # link: also read the matching Policy <-> Procedure item of the same policy
    "+nbrs+whole+link": dict(neighbours=True, link=True, whole=True),
    # depth 20 runs before depth 40 so its timing is not helped by cached scores
    "+rrB20+n": dict(rerank=True, rerank_blend=1.0, rerank_depth=20, neighbours=True),
    "+rrB40+n": dict(rerank=True, rerank_blend=1.0, rerank_depth=40, neighbours=True),
    # split: each part of the question (split_query.py) is searched on its own and the
    # rankings take turns; +full keeps the whole question as one more ranking
    "+split": dict(split=True, neighbours=True),
    "+split+rB20": dict(split=True, rerank=True, rerank_blend=1.0, rerank_depth=20, neighbours=True),
    "+parts+rB20": dict(split=True, parts_with_full=False, rerank=True, rerank_blend=1.0,
                        rerank_depth=20, neighbours=True),
    # cap: no policy fills more than N of the clauses read; freed places go to other policies
    "+nbrs+cap7": dict(neighbours=True, cap=7),
    "+nbrs+cap6": dict(neighbours=True, cap=6),
    "+nbrs+cap5": dict(neighbours=True, cap=5),
    "+pref+nbrs": dict(prefer=True, neighbours=True),
    "+pref+n+cap7": dict(prefer=True, neighbours=True, cap=7),
    "+pref+rB20": dict(prefer=True, rerank=True, rerank_blend=1.0, rerank_depth=20, neighbours=True),
    "+pref+rB40": dict(prefer=True, rerank=True, rerank_blend=1.0, rerank_depth=40, neighbours=True),
    "+pref+split": dict(prefer=True, split=True, neighbours=True),
    "+pref+spl+rB": dict(prefer=True, split=True, rerank=True, rerank_blend=1.0, rerank_depth=20,
                         neighbours=True),
    # glossary (EXPERIMENTS.md 3.16): the question's closest definitions add their terms to
    # the keyword query (exp), give clauses using those terms a fourth ranking (lay), or both
    "+n+gExp": dict(neighbours=True, glossary="expand"),
    "+n+gLay": dict(neighbours=True, glossary="layer"),
    "+n+gBoth": dict(neighbours=True, glossary="both"),
}
# keyword weight sweep (search.KEYWORD_WEIGHT is 0.5): kwW alone, kwW+n with neighbours
for _w in (0, 0.25, 0.5, 0.75, 1.0):
    MODES[f"kw{_w:g}"] = dict(neighbours=False, kw_weight=_w)
    MODES[f"kw{_w:g}+n"] = dict(neighbours=True, kw_weight=_w)
DEPTH = 50
READ = 8      # clauses Reed reads per question (before any added by references)


PARTS = load_parts()   # question text -> search queries from split_query.py
ONLY = None


def member_ids(r) -> list[str]:
    return [m["id"] if isinstance(m, dict) else m for m in (r.get("members") or [])]


def is_gold(r, gold) -> bool:
    """The result is, or contains, a correct clause (a whole part or window holds
    several clauses)."""
    return r["id"] in gold or any(m in gold for m in member_ids(r))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", action="append")
    ap.add_argument("--no-rewrite", action="store_true", help="keep 'the MCP' as written")
    ap.add_argument("--reranker", help="cross-encoder for the rerank modes (default: search.RERANKER)")
    ap.add_argument("--modes", help="comma-separated subset of MODES to run")
    ap.add_argument("--index", default="data/index")
    ap.add_argument("--data", default="data/policies")
    search_pg.add_args(ap)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    global ONLY
    ONLY = set(a.modes.split(",")) if a.modes else None
    s = search_pg.open_searcher(a, a.index, a.data)
    print(f"index: {'the vector database' if a.dsn else a.index}")
    if a.reranker:
        s.reranker_name = a.reranker
    print(f"reranker: {s.reranker_name}")
    rewrite = not a.no_rewrite
    print(f"'the MCP' rewrite: {'on' if rewrite else 'off'}")
    for path in a.set or ["data/eval/hospice_retrieval.json", "data/eval/ecm_retrieval.json"]:
        print(f"\n==================== {path}")
        run(s, json.loads(Path(path).read_text(encoding="utf-8")), rewrite)


def run(s, ev, rewrite=True):
    # "read" = the correct clause is among what Reed would read: the top 8,
    # plus any clauses added by the neighbour / reference steps.
    # A set may name the policies its rules belong to ("prefer"); a question
    # may also carry its own list, which then wins.
    prefer = ev.get("prefer") or (s.program_policies(ev["program"]) if ev.get("program") else None)
    has_prefer = bool(prefer) or any(q.get("prefer") for q in ev["questions"])
    modes = [m for m in MODES if (has_prefer or not MODES[m].get("prefer"))
             and (not ONLY or m in ONLY)]
    ranks, read, sizes, secs, allp, most, words = ({m: {} for m in modes} for _ in range(7))
    for q in ev["questions"]:
        for m in modes:
            t0 = time.perf_counter()
            opts = dict(MODES[m])
            opts["prefer"] = q.get("prefer", prefer) if opts.get("prefer") else None
            if opts.pop("split", False):
                got_parts = PARTS.get(q["text"], [])
                opts["parts"] = got_parts if len(got_parts) > 1 else None
            expand = {x: opts.pop(x, False) for x in ("neighbours", "follow", "link")}
            expand["max_per_policy"] = opts.pop("cap", None)   # only for what Reed reads
            whole = opts.pop("whole", False)
            args = dict(aliases=q.get("aliases", []), rewrite=rewrite, **opts)
            res = s.search(q["text"], k=DEPTH, **args)
            ranks[m][q["q"]] = next((i + 1 for i, r in enumerate(res) if is_gold(r, q["gold"])), None)
            got = s.search(q["text"], k=READ, **args, **expand)
            if whole:
                got = s.read_whole(got)
            words[m][q["q"]] = sum(len(r["text"].split()) for r in got)
            sizes[m][q["q"]] = len(got)
            per = {}
            for r in got:
                per[r["policy"]] = per.get(r["policy"], 0) + 1
            most[m][q["q"]] = max(per.values())
            hit = next((r for r in got if is_gold(r, q["gold"])), None)
            read[m][q["q"]] = hit and (hit["how"] or "top")
            got_ids = {r["id"] for r in got} | {m for r in got for m in member_ids(r)}
            allp[m][q["q"]] = all(got_ids & set(g) for g in q.get("parts_gold", [q["gold"]]))
            secs[m][q["q"]] = time.perf_counter() - t0

    n = len(ev["questions"])
    print(f"{n} labelled questions; first correct clause at rank r (— = not in top {DEPTH}); "
          "'+n' / '+r' = reached only as a neighbour / through a reference")
    if prefer:
        print(f"+prefer = favouring {', '.join(prefer)}")
    elif has_prefer:
        print("+prefer = favouring each question's own policy list (see the set's prefer_note)")
    print("\nQ    " + "".join(f"{m:>11}" for m in modes))
    for q in ev["questions"]:
        cells = []
        for m in modes:
            r = ranks[m][q["q"]] or "—"
            how = read[m][q["q"]]
            mark = {"neighbour": " +n", "reference": " +r"}.get(how, "")
            cells.append(f"{str(r) + mark:>11}")
        print(f"Q{q['q']:<4}" + "".join(cells))
    print()
    for label, k in (("top 1", 1), ("top 3", 3), ("top 8", 8)):
        print(f"{label:<5}" + "".join(
            f"{sum(1 for r in ranks[m].values() if r and r <= k):>8}/{n:<2}" for m in modes))
    print("read " + "".join(f"{sum(1 for v in read[m].values() if v):>8}/{n:<2}" for m in modes))
    print("words" + "".join(f"{round(sum(words[m].values()) / n):>11}" for m in modes)
          + "   (words Reed reads per question, average)")
    if any(q.get("parts_gold") for q in ev["questions"]):
        print("all  " + "".join(f"{sum(allp[m].values()):>8}/{n:<2}" for m in modes)
              + "   (every part's clause read; differs from 'read' only for "
              + ", ".join(f"Q{q['q']}" for q in ev["questions"] if q.get("parts_gold")) + ")")
    print("MRR  " + "".join(
        f"{sum(1 / r for r in ranks[m].values() if r) / n:>11.2f}" for m in modes))
    print("avg #" + "".join(f"{sum(sizes[m].values()) / n:>11.1f}" for m in modes))
    print("most1" + "".join(f"{sum(most[m].values()) / n:>11.1f}" for m in modes)
          + "   (clauses read from the single most-used policy)")
    print("sec/q" + "".join(f"{sum(secs[m].values()) / n:>11.2f}" for m in modes)
          + "   (first rerank mode includes scoring; later ones reuse cached scores)")

    print("\nExpected gaps: what Reed would read with blended rerank of 20 + neighbours"
          f"{' + preferred policies' if prefer else ''}: top 3 plus everything added "
          "(should not truly answer the question)")
    for q in ev.get("expected_gaps", []):
        print(f"\nQ{q['q']} ({q['why']})")
        got = s.search(q["text"], k=READ, aliases=q.get("aliases", []), prefer=q.get("prefer", prefer),
                       rewrite=rewrite, neighbours=True, rerank=True, rerank_blend=1.0, rerank_depth=20)
        for r in got[:3] + [r for r in got if r["via"]]:
            via = f" [{r['how']} of {r['via']}]" if r["via"] else ""
            print(f"   {r['id']}{via}  {r['title'][:45]}  | {r['text'][:100]!r}")


if __name__ == "__main__":
    main()
