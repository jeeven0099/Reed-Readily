"""Scores the verdict step on the 33 hand-labelled test items.

    python readily/eval_verdict.py --dry-run                     # builds every request, estimates cost, sends nothing
    python readily/eval_verdict.py --model sonnet-5-5     # billed
    python readily/eval_verdict.py --model opus-5-5       # billed
    python readily/eval_verdict.py --model sonnet-5-5 --mode lenient   # billed: the lenient prompt

Answers are cached in data/llm/responses, so re-running the same model costs nothing.
Per-item results go to data/eval/verdict_results.<model>.json (.<model>.lenient.json in lenient mode).
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import search_pg                     # noqa: E402
from verdict import Judge            # noqa: E402
from llm import PRICES               # noqa: E402
from split_query import load_parts   # noqa: E402
from apl import load as load_apl     # noqa: E402

EVAL = Path("data/eval")
RUN_A = Path("../readily-module/data/ecm/extracted/VIII/xhigh/run_A.json")


def stored_elements() -> dict:
    """Question text -> the elements saved with that rule when it was extracted (Run A).
    A rule saved with no elements is one demand: its obligation is the single element."""
    if not RUN_A.exists():
        return {}
    items = json.load(open(RUN_A, encoding="utf-8"))["items"]
    return {it["question"]: (it["elements"] or [it["obligation"]]) for it in items}
OUT_TOKENS_GUESS = 1500   # thinking + JSON per request, for the dry-run estimate


def items():
    """(id, requirement, source, aliases, program, apl passage) for the 33 labelled items."""
    psg = load_apl()
    h = json.load(open(EVAL / "hospice_retrieval.json", encoding="utf-8"))
    e = json.load(open(EVAL / "ecm_retrieval.json", encoding="utf-8"))
    for q in h["questions"] + h["expected_gaps"]:
        p = psg.get(str(q["q"]))
        yield (f"H{q['q']}", q["text"], f"DHCS Regulatory Questionnaire Q{q['q']} (APL 25-008)", (), None,
               {**p, "document": "APL 25-008"} if p and p.get("found") else None)
    for q in e["questions"] + e["expected_gaps"]:
        yield (q["q"], q["text"], f"ECM Policy Guide, Section VIII (Updated January 2026), item {q['q']}",
               q.get("aliases", ()), e.get("program"), None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="opus-5-5", choices=sorted(PRICES))
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mode", default="strict", choices=["strict", "lenient"],
                    help="lenient: up to 3 related citations per element (prompts/verdict_system_lenient.md)")
    ap.add_argument("--only", nargs="*", help="item ids, e.g. A36 H11")
    ap.add_argument("--no-apl", action="store_true", help="leave out the APL passage")
    ap.add_argument("--model-splits", action="store_true",
                    help="old behaviour: let Reed split every requirement itself")
    ap.add_argument("--out", help="write the per-item results here (default data/eval/verdict_results.<model>.json)")
    search_pg.add_args(ap, reed=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    labels = {x["id"]: x for x in json.load(open(EVAL / "verdict_labels.json", encoding="utf-8"))["labels"]}
    reed = None
    if not a.dry_run:
        from llm import Reed
        reed = Reed(a.model, a.effort)
    s = search_pg.open_searcher(a)
    search_pg.use_reed_store(a, s)
    judge = Judge(s, reed, mode=a.mode)
    stored = {} if a.model_splits else {**load_parts(), **stored_elements()}

    rows, in_tok = [], 0
    for iid, text, source, aliases, program, passage in items():
        if a.only and iid not in a.only:
            continue
        lab = labels[iid]
        step = f"eval.{iid}" if a.mode == "strict" else f"eval.{a.mode}.{iid}"
        out = judge.run(text, source, aliases, program, step=step, elements=stored.get(text),
                        passage=None if a.no_apl else passage)
        if a.dry_run:
            n = sum(len(u) for u in out["requests"]) // 4 + 950  # + system prompt
            in_tok += n
            print(f"{iid:5} ~{n:5} input tokens, {len(out['clauses_shown'])} clauses")
            continue
        exp, ok_also = lab["expected"], lab["acceptable"]
        got = out["verdict"]
        mark = "exact" if got == exp else ("ok" if got in ok_also else "WRONG")
        bad_quotes = sum(1 for e in out["elements"] if e.get("quote_verified") is False)
        n_ep = len(out["element_problems"])
        n_comb, n_unrel = out.get("combined", 0), out.get("unrelated_blocked", 0)
        rows.append({"id": iid, "expected": exp, "acceptable": ok_also, "got": got,
                     "model_verdict": out["model_verdict"], "mark": mark, "rounds": out["rounds"],
                     "looked_in": out["looked_in"], "bad_quotes": bad_quotes, "cost_usd": out["cost_usd"],
                     "explanation": out["explanation"], "elements": out["elements"],
                     "requirement": text, "source": source, "clauses": out["clauses"],
                     "stored_elements": stored.get(text), "element_problems": out["element_problems"],
                     **{k: out[k] for k in ("split_problem", "combined", "unrelated_blocked") if k in out}})
        print(f"{iid:5} expected {exp:11} got {got:11} {mark:5} rounds={out['rounds']} "
              f"{'look_in=' + ','.join(out['looked_in']) if out['looked_in'] else ''}"
              f"{f' bad_quotes={bad_quotes}' if bad_quotes else ''}"
              f"{f' element_problems={n_ep}' if n_ep else ''}"
              f"{f' combined={n_comb}' if n_comb else ''}"
              f"{f' unrelated_blocked={n_unrel}' if n_unrel else ''}"
              f"{' split_problem' if out.get('split_problem') else ''}"
              f"  ${out['cost_usd']:.3f}")

    if a.dry_run:
        n_items = sum(1 for _ in items()) if not a.only else len(a.only)
        for m, p in PRICES.items():
            usd = (in_tok * p["in"] + n_items * OUT_TOKENS_GUESS * p["out"]) / 1e6
            print(f"{m}: ~{in_tok} input + ~{n_items * OUT_TOKENS_GUESS} output tokens -> ~${usd:.2f} "
                  f"(first round only; second looks add a little)")
        return

    n = len(rows)
    exact = sum(r["mark"] == "exact" for r in rows)
    ok = exact + sum(r["mark"] == "ok" for r in rows)
    false_cov = [r["id"] for r in rows if r["got"] == "covered" and r["expected"] != "covered"
                 and "covered" not in r["acceptable"]]
    yes_no = sum((r["got"] == "covered") == (r["expected"] == "covered") for r in rows)
    print(f"\n{a.model} ({a.mode}): exact {exact}/{n}, exact or acceptable {ok}/{n}, Yes/No agrees {yes_no}/{n}")
    print(f"false 'covered' (the costliest mistake): {false_cov or 'none'}")
    print(f"conflicts caught: {[r['id'] for r in rows if r['expected'] == 'conflict' and r['got'] == 'conflict']}")
    print(f"quotes that failed the check: {sum(r['bad_quotes'] for r in rows)}")
    print(f"second looks: {sum(r['rounds'] == 2 for r in rows)}; spent this run ${sum(r['cost_usd'] for r in rows):.2f}")
    print(f"element problems (stored elements not answered one-for-one): "
          f"{[r['id'] for r in rows if r['element_problems']] or 'none'}")
    if a.mode == "lenient":
        print(f"elements shown by several citations: {sum(r.get('combined', 0) for r in rows)}; "
              f"blocked as unrelated policies: {sum(r.get('unrelated_blocked', 0) for r in rows)}; "
              f"split problems reported: {[r['id'] for r in rows if r.get('split_problem')] or 'none'}")
    if not a.only:
        tag = "" if a.mode == "strict" else f".{a.mode}"
        json.dump(rows, open(a.out or EVAL / f"verdict_results.{a.model}{tag}.json", "w", encoding="utf-8"),
                  indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
