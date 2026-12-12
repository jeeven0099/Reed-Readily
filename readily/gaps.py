"""Turn checked rules into Alex's gap list, keeping mandatory gaps apart from recommendations.

Every rule is checked against the P&Ps, whatever its strength. But a P&P that does not adopt
a "should" or "may" is not out of compliance, so those results are listed separately:

  gaps                      must / must_not / expected / right / change, not covered
  recommended_not_adopted   should / may, not covered
  context_not_reflected     scope / exempt (limits or relief on other rules), not covered

A conflict (a P&P sets a weaker standard) is listed in its tier with conflict first.

    python readily/gaps.py data/eval/verdict_results.sonnet-5-5.json   # demo on the test items
"""
from __future__ import annotations

import json, sys
from pathlib import Path

TIER = {
    "must": "gap", "must_not": "gap", "expected": "gap", "right": "gap", "change": "gap",
    "should": "recommended", "may": "recommended",
    "scope": "context", "exempt": "context",
}
GROUP = {"gap": "gaps", "recommended": "recommended_not_adopted", "context": "context_not_reflected"}
ORDER = {"conflict": 0, "not_covered": 1, "partial": 2}


def tier(strength: str) -> str:
    return TIER.get(strength, "gap")     # unknown strength: treat as mandatory, never hide it


def gap_list(checked: list[dict]) -> dict[str, list[dict]]:
    """checked: rules with their check result ({strength, verdict, ...}). Covered rules drop out."""
    out = {g: [] for g in GROUP.values()}
    for r in checked:
        if r["verdict"] == "covered":
            continue
        out[GROUP[tier(r.get("strength", "must"))]].append(r)
    for rows in out.values():
        rows.sort(key=lambda r: (ORDER.get(r["verdict"], 9), r.get("part", ""), r.get("id", "")))
    return out


def main():
    """Demo: the 16 ECM test items, with their strengths from Run A."""
    sys.stdout.reconfigure(encoding="utf-8")
    results = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    run_a = Path(__file__).resolve().parents[2] / "readily-module/data/ecm/extracted/VIII/xhigh/run_A.json"
    strength = {it["question"]: it["strength"] for it in json.loads(run_a.read_text(encoding="utf-8"))["items"]}
    checked = [{"id": r["id"], "verdict": r["got"], "strength": strength[r["requirement"]],
                "requirement": r["requirement"]} for r in results if r["requirement"] in strength]
    for group, rows in gap_list(checked).items():
        print(f"\n{group} ({len(rows)})")
        for r in rows:
            print(f"  {r['id']:4} {r['verdict']:11} {r['strength']:8} {r['requirement'][:90]}")
    print(f"\ncovered: {sum(r['verdict'] == 'covered' for r in checked)} of {len(checked)}")


if __name__ == "__main__":
    main()
