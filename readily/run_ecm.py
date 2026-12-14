"""Step 4 of the ECM job: check every January 2026 rule against the P&Ps, then build the gap list.

Input:  data/ecm/requirements_jan2026.json (extract_rules.py), the rules with their Guide sentences.
Output: data/ecm/checks.<model>.json   one verdict per rule, with quotes and the clauses read,
                                        saved after every rule (a stopped run loses nothing)
        data/ecm/gaps.<model>.json     the gap list for Alex (gaps.py): mandatory gaps,
                                        recommendations not adopted, context not reflected

Same setup as the questionnaire (search small pieces + neighbours, read whole items + the
matching Policy <-> Procedure item), limited to ECM policies first and using each rule's aliases.
Reed responses are cached, so a re-run only pays for rules whose text changed.

    python readily/run_ecm.py --dry-run                  # estimate, sends nothing
    python readily/run_ecm.py                            # billed
    python readily/run_ecm.py --only VIII.auth IV.1.A    # billed, some parts
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm import PRICES                                  # noqa: E402
from gaps import gap_list, tier                         # noqa: E402
import search_pg                                        # noqa: E402

RULES = Path("data/ecm/requirements_jan2026.json")
UNITS = Path("data/ecm/updated_units.json")
TOKENS_IN, TOKENS_OUT = 14600, 575    # per rule, measured on the 121-rule ECM run (glossary on, second looks included)


def source_line(rule: dict, units: dict) -> str:
    u = units.get(rule["part"], {})
    pages = u.get("pages") or []
    pg = f", pages {pages[0]}-{pages[-1]}" if len(pages) > 1 else (f", page {pages[0]}" if pages else "")
    return f"DHCS ECM Policy Guide, {u.get('title', rule['part'])} (Updated January 2026){pg}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet-5-5", choices=sorted(PRICES))
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--only", nargs="*", help="part ids, e.g. VIII.auth")
    ap.add_argument("--tiers", nargs="*", default=["gap", "recommended"],
                    help="which rule tiers to check (gap, recommended, context); context rules "
                         "are background, not duties, so they are skipped unless asked for")
    ap.add_argument("--dry-run", action="store_true")
    search_pg.add_args(ap, reed=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    rules = [r for r in json.loads(RULES.read_text(encoding="utf-8")) if (not a.only or r["part"] in a.only)
             and tier(r.get("strength", "must")) in a.tiers]
    units = json.loads(UNITS.read_text(encoding="utf-8"))
    units = {u["id"]: u for u in (units["units"] if isinstance(units, dict) else units)}
    by_tier = Counter(tier(r.get("strength", "must")) for r in rules)
    by_part = Counter(r["part"] for r in rules)

    if a.dry_run:
        pv = PRICES[a.model]
        usd = len(rules) * (TOKENS_IN * pv["in"] + TOKENS_OUT * pv["out"]) / 1e6
        print(f"{len(rules)} rules from {len(by_part)} parts; by tier {dict(by_tier)}")
        for p, n in sorted(by_part.items()):
            print(f"  {p:18} {n}")
        print(f"verdicts on {a.model}: ~${usd:.2f} (+ a little for second looks)")
        return

    from llm import Reed
    from verdict import Judge

    searcher = search_pg.open_searcher(a)
    search_pg.use_reed_store(a, searcher)
    judge = Judge(searcher, Reed(a.model, a.effort))
    out_path = Path(f"data/ecm/checks.{a.model}.json")
    saved = {r["id"]: r for r in json.loads(out_path.read_text(encoding="utf-8"))} if out_path.exists() else {}
    order = {r["id"]: k for k, r in enumerate(json.loads(RULES.read_text(encoding="utf-8")))}

    for k, rule in enumerate(rules, 1):
        res = judge.run(rule["question"], source_line(rule, units), aliases=rule.get("aliases") or (),
                        program="ECM", step=f"ecm.{rule['id']}",
                        elements=rule.get("elements") or [rule["obligation"]])
        saved[rule["id"]] = {**{f: rule.get(f) for f in ("id", "part", "strength", "type", "actor", "obligation",
                                                         "question", "sources", "review_flags")},
                             "tier": tier(rule.get("strength", "must")), "guide": source_line(rule, units), **res}
        out_path.write_text(json.dumps(sorted(saved.values(), key=lambda r: order.get(r["id"], 1e9)),
                                       indent=1, ensure_ascii=False), encoding="utf-8")
        bad = sum(1 for e in res["elements"] if e.get("quote_verified") is False)
        print(f"{k:>3}/{len(rules)} {rule['id']:28} {rule.get('strength', ''):9} {res['verdict']:11}"
              f" rounds={res['rounds']}{' bad_quotes=' + str(bad) if bad else ''}  ${res['cost_usd']:.3f}")

    rows = [saved[r["id"]] for r in rules]
    groups = gap_list(rows)
    gaps_path = Path(f"data/ecm/gaps.{a.model}.json")
    gaps_path.write_text(json.dumps(groups, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(rows)} rules: {dict(Counter(r['verdict'] for r in rows))}")
    for g, rs in groups.items():
        print(f"  {g}: {len(rs)}")
    print(f"quotes that failed the check: "
          f"{sum(1 for r in rows for e in r['elements'] if e.get('quote_verified') is False)}")
    print(f"second looks: {sum(r['rounds'] == 2 for r in rows)}; spent this run ${sum(r['cost_usd'] for r in rows):.2f}")
    print(f"wrote {out_path} and {gaps_path}")


if __name__ == "__main__":
    main()
