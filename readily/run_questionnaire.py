"""Answers the DHCS Regulatory Questionnaire (data/questionnaire/questions.json).

For each question:
  1. its APL passage (readily/apl.py) - free
  2. its parts with roles (split_query.py; Haiku, once per question, saved)
  3. search + verdict + code checks (verdict.py; Sonnet)

Answers go to data/questionnaire/answers.<model>.json, saved after every question,
so a stopped run loses nothing and a re-run reuses cached answers for free.
Questions that have a hand label (data/eval/verdict_labels.json, ids H<n>) are scored.

    python readily/run_questionnaire.py --dry-run            # estimate, sends nothing
    python readily/run_questionnaire.py                      # billed
    python readily/run_questionnaire.py --only 25 55         # billed, two questions
    python readily/run_questionnaire.py --tag windows --index data/index.windows \
        --data data/policies.windows --whole 0               # another setup, own answers file
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm import PRICES                                               # noqa: E402
from split_query import load_parts, split_roles, roles_input, SYSTEM_ROLES   # noqa: E402
from apl import load as load_apl                                     # noqa: E402
import search_pg                                                     # noqa: E402

QUESTIONS = Path("data/questionnaire/questions.json")
LABELS = Path("data/eval/verdict_labels.json")
APL_ID = "APL 25-008"
VERDICT_TOKENS_IN, VERDICT_TOKENS_OUT = 5200, 1500    # per question, incl. instructions (measured ~3-4k + ~1.5k)
SPLIT_TOKENS_OUT = 800


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet-5-5", choices=sorted(PRICES))
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--split-model", default="haiku-5-5", choices=sorted(PRICES))
    ap.add_argument("--only", nargs="*", type=int, help="question numbers")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--index", default="data/index")
    ap.add_argument("--data", default="data/policies")
    ap.add_argument("--whole", type=int, default=None,
                    help="read whole parts up to this many words (default verdict.READ_WHOLE_WORDS; 0 = off)")
    ap.add_argument("--no-link", dest="link", action="store_false",
                    help="do not also read the matching Policy <-> Procedure item (on by default)")
    ap.add_argument("--search-defs", action="store_true",
                    help="also search the definitions themselves and show the ones found (search.definitions)")
    ap.add_argument("--tag", help="answers go to answers.<model>.<tag>.json")
    search_pg.add_args(ap, reed=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    qs = [q for q in json.loads(QUESTIONS.read_text(encoding="utf-8")) if not a.only or q["n"] in a.only]
    psg = load_apl()
    passage = {q["n"]: ({**psg[str(q["n"])], "document": APL_ID}
                        if psg.get(str(q["n"]), {}).get("found") else None) for q in qs}
    parts = load_parts()
    to_split = [q for q in qs if q["text"] not in parts]

    if a.dry_run:
        ps, pv = PRICES[a.split_model], PRICES[a.model]
        split_usd = sum(((len(SYSTEM_ROLES) + len(roles_input(q["text"], passage[q["n"]]))) / 4 * 1.3 * ps["in"]
                         + SPLIT_TOKENS_OUT * ps["out"]) / 1e6 for q in to_split)
        verdict_usd = len(qs) * (VERDICT_TOKENS_IN * pv["in"] + VERDICT_TOKENS_OUT * pv["out"]) / 1e6
        print(f"{len(qs)} questions, {sum(1 for v in passage.values() if v)} with an APL passage")
        print(f"split {len(to_split)} on {a.split_model}: ~${split_usd:.3f}")
        print(f"verdicts on {a.model}: ~${verdict_usd:.2f} (+ a little for second looks)")
        return

    from llm import Reed
    from verdict import Judge, READ_WHOLE_WORDS

    searcher = search_pg.open_searcher(a, a.index, a.data)
    search_pg.use_reed_store(a, searcher)
    splitter = Reed(a.split_model, "low")
    for k, q in enumerate(to_split, 1):
        p, cost = split_roles(splitter, q["text"], passage[q["n"]], parts)
        print(f"split {k}/{len(to_split)} Q{q['n']}: {len(p)} parts ${cost:.5f}")

    labels = {x["id"]: x for x in json.loads(LABELS.read_text(encoding="utf-8"))["labels"]}
    whole = READ_WHOLE_WORDS if a.whole is None else (a.whole or None)
    judge = Judge(searcher, Reed(a.model, a.effort), whole_words=whole, link=a.link,
                  search_defs=a.search_defs)
    print(f"setup: index {'the vector database' if a.dsn else a.index}, whole parts {whole or 'off'}, link {'on' if a.link else 'off'}")
    out_path = Path(f"data/questionnaire/answers.{a.model}{'.' + a.tag if a.tag else ''}.json")
    saved = {r["n"]: r for r in json.loads(out_path.read_text(encoding="utf-8"))} if out_path.exists() else {}

    for q in qs:
        n = q["n"]
        r = judge.run(q["text"], f"DHCS Regulatory Questionnaire Q{n} ({APL_ID})", step=f"questionnaire.Q{n}",
                      elements=parts[q["text"]], passage=passage[n])
        lab = labels.get(f"H{n}")
        mark = ""
        if lab:
            mark = ("exact" if r["verdict"] == lab["expected"]
                    else "ok" if r["verdict"] in lab["acceptable"] else "WRONG")
        saved[n] = {"n": n, "reference": q["reference"], "question": q["text"], "parts": parts[q["text"]],
                    "apl_passage": passage[n], "label": lab and {"expected": lab["expected"],
                                                                 "acceptable": lab["acceptable"], "mark": mark},
                    **r}
        out_path.write_text(json.dumps([saved[k] for k in sorted(saved)], indent=1, ensure_ascii=False),
                            encoding="utf-8")
        bad = sum(1 for e in r["elements"] if e.get("quote_verified") is False)
        print(f"Q{n:<3} {r['answer']:3} {r['verdict']:11} rounds={r['rounds']}"
              f"{' bad_quotes=' + str(bad) if bad else ''}"
              f"{'  label ' + lab['expected'] + ' -> ' + mark if lab else ''}  ${r['cost_usd']:.3f}")

    rows = [saved[q["n"]] for q in qs]
    from collections import Counter
    print(f"\n{len(rows)} questions: Yes {sum(r['answer'] == 'Yes' for r in rows)}, "
          f"No {sum(r['answer'] == 'No' for r in rows)}; {dict(Counter(r['verdict'] for r in rows))}")
    lab_rows = [r for r in rows if r["label"]]
    if lab_rows:
        ex = sum(r["label"]["mark"] == "exact" for r in lab_rows)
        ok = ex + sum(r["label"]["mark"] == "ok" for r in lab_rows)
        fc = [f"Q{r['n']}" for r in lab_rows if r["verdict"] == "covered"
              and "covered" not in [r["label"]["expected"], *r["label"]["acceptable"]]]
        print(f"labelled {len(lab_rows)}: exact {ex}, exact or acceptable {ok}; false 'covered': {fc or 'none'}")
    print(f"quotes that failed the check: {sum(1 for r in rows for e in r['elements'] if e.get('quote_verified') is False)}")
    print(f"second looks: {sum(r['rounds'] == 2 for r in rows)}; "
          f"spent this run ${splitter.spent + sum(r['cost_usd'] for r in rows):.2f}")


if __name__ == "__main__":
    main()
