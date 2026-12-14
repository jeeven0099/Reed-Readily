"""Turn the updated ECM Guide parts into checklist rules (requirements), one Reed call per part.

Input:  data/ecm/unit_registers.json (guide_register.py): each part's numbered sentences.
Output: data/ecm/rules/<part>.json, and data/ecm/requirements_jan2026.json with every rule for
        the January 2026 update: new ones from this script plus the Section VIII rules reused
        from the earlier Run A extraction.

Code checks that every sentence id in a part is cited by a rule or ruled exactly once. If not,
one follow-up call asks Reed to fix only those problems. Then, free:
  - rule_checks.fidelity: every number, unit and month in a rule must appear in the sentences
    it cites; failures are saved on the rule as review_flags for Alex to look at;
  - gaps.tier: must/expected... rules are "gap", should/may "recommended", scope/exempt "context".

  python readily/extract_rules.py --dry-run        # cost estimate, no calls
  python readily/extract_rules.py                  # billed
"""
from __future__ import annotations

import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "data/ecm/unit_registers.json"
OUT_DIR = ROOT / "data/ecm/rules"
OUT = ROOT / "data/ecm/requirements_jan2026.json"
RUN_A = ROOT.parent / "readily-module/data/ecm/extracted/VIII/xhigh/run_A.json"
SYSTEM = (Path(__file__).parent / "prompts/extract_system.md").read_text(encoding="utf-8")
REUSE = ("VIII.referrals", "VIII.auth", "VIII.streamlined")  # already extracted by Run A
RULINGS = ["background", "rationale", "example", "heading", "caption", "lead_in", "dhcs_only",
           "link_pointer", "definition"]

S = lambda **kw: {"type": "string", **kw}
A = lambda items: {"type": "array", "items": items}
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["rules", "rulings"],
    "properties": {
        "rules": A({"type": "object", "additionalProperties": False,
                    "required": ["actor", "strength", "type", "obligation", "question", "elements",
                                 "scope", "dates", "aliases", "sources"],
                    "properties": {
                        "actor": S(), "strength": S(enum=["must", "must_not", "expected", "should", "may",
                                                          "right", "exempt", "change", "scope"]),
                        "type": S(enum=["pp_requirement", "operational", "external_reference"]),
                        "obligation": S(), "question": S(), "elements": A(S()), "scope": S(),
                        "dates": A(S()), "aliases": A(S()), "sources": A(S())}}),
        "rulings": A({"type": "object", "additionalProperties": False, "required": ["id", "ruling", "reason"],
                      "properties": {"id": S(), "ruling": S(enum=RULINGS), "reason": S()}}),
    },
}


def part_text(u: dict) -> str:
    lines, head = [], None
    for s in u["sentences"]:
        if s["heading"] != head:
            head = s["heading"]
            lines.append(f"\n## {head}")
        tag = "" if s["kind"] in ("paragraph", "list_item") else f" [{s['kind']}]"
        lines.append(f"<{s['id']}> (p{s['page']}){tag} {s['text']}")
    return "\n".join(lines).strip()


def user_message(u: dict) -> str:
    ids = "\n".join(s["id"] for s in u["sentences"])
    return (f"Guide part: {u['title']} (pages {u['pages'][0]}-{u['pages'][-1]})\n\n"
            f"<part>\n{part_text(u)}\n</part>\n\n<register count=\"{len(u['sentences'])}\">\n{ids}\n</register>\n\n"
            "Return every rule in this part and a ruling for every id that no rule cites.")


def problems(u: dict, parsed: dict) -> list[str]:
    ids = [s["id"] for s in u["sentences"]]
    cited = {i for r in parsed["rules"] for i in r["sources"]}
    ruled = [x["id"] for x in parsed["rulings"]]
    out = [f"{i}: not cited by any rule and not ruled" for i in ids if i not in cited and i not in ruled]
    out += [f"{i}: both cited and ruled" for i in ids if i in cited and i in ruled]
    out += [f"{i}: ruled more than once" for i in set(ruled) if ruled.count(i) > 1]
    out += [f"{i}: not an id in this part" for i in (cited | set(ruled)) - set(ids)]
    out += [f"rule {k + 1} has no elements" for k, r in enumerate(parsed["rules"]) if not r["elements"]]
    return out


def extract_part(reed, u: dict, step: str | None = None, origin: str = "extract_rules.py") -> dict:
    """One part -> its rules and rulings: one Reed call, plus one fix call if the code check
    finds sentences that are not accounted for. step names the cached response (default
    extract.<part id>). Returns part, rules, rulings, unresolved, cost_usd, cached."""
    step = step or f"extract.{u['id']}"
    user = user_message(u)
    r = reed.call(step, SYSTEM, user, SCHEMA)
    parsed, bad, cost, cached = r["parsed"], problems(u, r["parsed"]), r["cost_usd"], r["cached"]
    if bad:
        fix = (user + "\n\nYour previous answer:\n" + json.dumps(parsed, ensure_ascii=False)
               + "\n\nThe code check found these problems:\n- " + "\n- ".join(bad)
               + "\n\nReturn the complete corrected answer, changing only what fixes these problems.")
        r2 = reed.call(f"{step}.fix", SYSTEM, fix, SCHEMA)
        parsed, bad = r2["parsed"], problems(u, r2["parsed"])
        cost, cached = cost + r2["cost_usd"], cached and r2["cached"]
    rules = [{"id": f"{u['id']}.{k}", "part": u["id"], "origin": origin, **x}
             for k, x in enumerate(parsed["rules"], 1)]
    return {"part": u["id"], "rules": rules, "rulings": parsed["rulings"], "unresolved": bad,
            "cost_usd": round(cost, 5), "cached": cached}


def estimate(units, model):
    from llm import PRICES
    p = PRICES[model]
    sys_tok = len(SYSTEM) / 3.6
    tin = sum(len(user_message(u)) / 3.6 for u in units)
    words = sum(u["words"] for u in units)
    rows = []
    for per_word in (6, 9):  # Run A on Opus at xhigh used about 9 output tokens per Guide word
        out = words * per_word
        usd = (tin * p["in"] + sys_tok * p["in"] * 1.25 + sys_tok * (len(units) - 1) * p["cache_read"]
               + out * p["out"]) / 1e6
        rows.append((per_word, out, usd))
    return words, tin + sys_tok * len(units), rows


def reuse_run_a(registers: dict) -> list[dict]:
    """Run A rules whose sources fall in an updated Section VIII part."""
    items = json.loads(RUN_A.read_text(encoding="utf-8"))["items"]
    owner = {s["id"]: uid for uid in REUSE for s in registers[uid]["sentences"]}
    out = []
    for k, it in enumerate(items, 1):
        parts = sorted({owner[s] for s in it["sources"] if s in owner})
        if parts:
            out.append({"id": f"{parts[0]}.A{k}", "part": parts[0], "origin": f"Run A item A{k}",
                        **{f: it[f] for f in ("actor", "strength", "type", "obligation", "question",
                                              "elements", "scope", "dates", "aliases", "sources")}})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet-5-5")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="comma-separated part ids")
    ap.add_argument("--combine-only", action="store_true",
                    help="no calls: rebuild the combined file from what is already saved")
    ap.add_argument("--dsn", help="keep Reed's answers and spend in this main database, not the files")
    ap.add_argument("--no-spend", action="store_true", help="only saved answers: never call the API")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    registers = {u["id"]: u for u in json.loads(REG.read_text(encoding="utf-8"))}
    units = [u for k, u in registers.items() if k not in REUSE and (not a.only or k in a.only.split(","))]

    if a.combine_only:
        finish(registers)
        return

    if a.dry_run:
        for model in (a.model, "opus-5-5"):
            words, tin, rows = estimate(units, model)
            print(f"{model}: {len(units)} parts, {words} words, ~{tin:,.0f} input tokens")
            for per_word, out, usd in rows:
                print(f"   at {per_word} output tokens per word (~{out:,.0f}): ${usd:.2f}")
        print(f"\nplus up to {len(units)} small fix calls if a part's sentences are not all accounted for")
        print(f"reused from Run A: {len(reuse_run_a(registers))} rules from {', '.join(REUSE)}")
        return

    from llm import Reed
    import search_pg
    search_pg.use_reed_store(a)
    reed = Reed(a.model, a.effort)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for u in units:
        res = extract_part(reed, u)
        (OUT_DIR / f"{u['id']}.json").write_text(json.dumps(
            {k: res[k] for k in ("part", "rules", "rulings", "unresolved")},
            indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{u['id']:12} rules {len(res['rules']):3}  rulings {len(res['rulings']):3}  "
              f"unresolved {len(res['unresolved'])}  {'(saved)' if res['cached'] else ''}")

    finish(registers)
    print(f"spent this run ${reed.spent:.2f}")


def finish(registers: dict) -> list[dict]:
    """Combine the reused and new rules, add tier and review flags, save. Free."""
    from rule_checks import fidelity, sentence_text
    from gaps import tier
    sentences = sentence_text()
    allrules = reuse_run_a(registers)
    for f in sorted(OUT_DIR.glob("*.json")):
        allrules += json.loads(f.read_text(encoding="utf-8"))["rules"]
    for r in allrules:
        if not r["elements"]:                 # Run A saved one-demand rules with no elements
            r["elements"] = [r["obligation"]]
        r["tier"] = tier(r["strength"])
        r["review_flags"] = fidelity(r, sentences)
    OUT.write_text(json.dumps(allrules, indent=1, ensure_ascii=False), encoding="utf-8")
    n = {t: sum(r["tier"] == t for r in allrules) for t in ("gap", "recommended", "context")}
    print(f"\n{len(allrules)} rules -> {OUT.relative_to(ROOT)}  ({n['gap']} mandatory, "
          f"{n['recommended']} recommended, {n['context']} context); "
          f"{sum(bool(r['review_flags']) for r in allrules)} flagged by the number/unit check")
    return allrules


if __name__ == "__main__":
    main()
