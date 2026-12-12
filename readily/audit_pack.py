"""Build a self-contained review pack of the latest verdict test, for an independent checker.

For each of the 33 items: the requirement, my expected label and reasoning, the latest Sonnet
verdict with its per-element results, the verdicts from the two earlier runs, and the full text,
location and PDF path of every policy clause Reed was shown.

  python readily/audit_pack.py   ->  data/eval/verdict_audit_pack.md and .json
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDFS = ROOT.parent / "Public Policies"
EV = ROOT / "data/eval"
RES = "verdict_results.sonnet-5-5"

load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
chunks = {c["id"]: c for c in map(json.loads, open(ROOT / "data/policies/chunks.jsonl", encoding="utf-8"))}
pols = {p["policy"]: p for p in map(json.loads, open(ROOT / "data/policies/policies.jsonl", encoding="utf-8"))}
labels = {x["id"]: x for x in load(EV / "verdict_labels.json")["labels"]}
runs = {"latest": load(EV / f"{RES}.json"), "general_v1": load(EV / f"{RES}.general_v1.json"),
        "original": load(EV / f"{RES}.before_general.json")}
runs = {k: {r["id"]: r for r in v} for k, v in runs.items()}
prompt = (ROOT / "readily/prompts/verdict_system.md").read_text(encoding="utf-8")


def clause(cid, how=None, via=None):
    c = chunks[cid]
    p = pols[c["policy"]]
    return {"id": cid, "policy": c["policy"], "policy_title": p["title"], "section": c["section"],
            "label": c["label"], "pages": [c["page_start"], c["page_end"]],
            "pdf": str(PDFS / p["folder"] / p["file"]), "policy_revised": p["revised"],
            "applies_to": p["applies"], "how_found": how or "search", "via": via, "text": c["text"]}


items = []
for iid, r in runs["latest"].items():
    lab = labels[iid]
    items.append({
        "id": iid, "source": r["source"], "requirement": r["requirement"],
        "my_label": {"expected": lab["expected"], "acceptable": lab.get("acceptable", []), "reason": lab.get("reason", "")},
        "latest_run": {"verdict": r["got"], "model_said": r["model_verdict"], "score_vs_my_label": r["mark"],
                       "explanation": r["explanation"], "second_look_in": r["looked_in"], "rounds": r["rounds"],
                       "elements": r["elements"]},
        "earlier_runs": {k: runs[k][iid]["got"] for k in ("original", "general_v1")},
        "clauses_shown": [clause(c["id"], c.get("how"), c.get("via")) for c in r["clauses"]],
    })

(EV / "verdict_audit_pack.json").write_text(json.dumps(
    {"verdict_rules": prompt, "items": items}, indent=1, ensure_ascii=False), encoding="utf-8")

md = [f"""# Verdict test: review pack (33 items)

## What this is

A test of the step that checks one requirement against CalOptima Health's Medi-Cal Policies & Procedures (P&Ps).
- **H items:** questions from the DHCS Regulatory Questionnaire (hospice, APL 25-008), quoted exactly.
- **A items:** rules from the ECM Policy Guide (January 2026), Section VIII, as written by an earlier extraction run.

For each item, Reed (Sonnet 5.5) was shown the policy clauses that local search found, listed under "Clauses shown". It judged each part (element) of the requirement, and the overall verdict was computed from those element statuses.

Three runs of the same 33 items:
- **original:** the first prompt.
- **general_v1:** added the rule that general clauses count.
- **latest:** tightened that rule. The full verdict rules are at the end of this file.

## What needs checking

The "My label" for each item is a hand label made during development with an AI coding assistant, **not an official answer key**. Both the label and the latest run can be wrong. For each item:
1. Is the expected label right, given the verdict rules and the policy clauses?
2. Is the latest run's verdict right? Are its element statuses right? Is each quote in the clause it cites?
3. Was a clause that should decide the item **not** shown? To look, use:
   - every clause: `{ROOT / 'data/policies/chunks.jsonl'}` (fields: id, policy, label, text, page_start, page_end);
   - the source PDFs: `{PDFS}`;
   - the questionnaire: `{ROOT.parent / 'Regulatory Questionnaire.pdf'}`;
   - the Guide: `{ROOT.parent / 'ECM Policy Guidelines.pdf'}`.

**Verdicts:**
- **covered:** every element met.
- **conflict:** at least one element where a clause sets a weaker standard.
- **partial:** some elements met, none in conflict.
- **not_covered:** no element met.

The questionnaire answer is Yes only for covered. Scope is Medi-Cal: clauses limited to OneCare, Medicare or PACE don't count. A general clause (such as "all Covered Services") counts when it clearly includes the named service, and is flagged.

The same data is in `verdict_audit_pack.json`.
"""]
for it in items:
    lab, lr = it["my_label"], it["latest_run"]
    md.append(f"\n---\n\n## {it['id']} ({it['source']})\n\n**Requirement:** {it['requirement']}\n")
    md.append(f"**My label:** {lab['expected']}" + (f" (also acceptable: {', '.join(lab['acceptable'])})" if lab['acceptable'] else "")
              + f"\n\n**My reasoning:** {lab['reason']}\n")
    md.append(f"**Latest run:** {lr['verdict']}" + (f" (model said {lr['model_said']})" if lr['model_said'] != lr['verdict'] else "")
              + f" | vs my label: {lr['score_vs_my_label']} | earlier runs: original {it['earlier_runs']['original']}, "
              f"general_v1 {it['earlier_runs']['general_v1']}"
              + (f" | second look in: {', '.join(lr['second_look_in'])}" if lr['second_look_in'] else "") + "\n")
    md.append(f"**Latest explanation:** {lr['explanation']}\n\n**Elements (latest run):**\n")
    md.append("| # | Element | Status | General | Clause | Quote | Note |\n|---|---|---|---|---|---|---|")
    cell = lambda s: (s or "").replace("|", "/").replace("\n", " ")
    for k, e in enumerate(lr["elements"], 1):
        md.append(f"| {k} | {cell(e['element'])} | {e['status']} | {'yes' if e.get('general') else ''} | "
                  f"{cell(e.get('clause_id'))} | {cell(e.get('quote'))} | {cell(e.get('note'))} |")
    md.append(f"\n**Clauses shown ({len(it['clauses_shown'])}):**\n")
    for c in it["clauses_shown"]:
        found = c["how_found"] + (f" via {c['via']}" if c["via"] else "")
        md.append(f"#### {c['id']}: {c['policy_title']}, {c['section']} {c['label']}\n"
                  f"pages {c['pages'][0]}-{c['pages'][1]} · {c['pdf']} · revised {c['policy_revised']} · "
                  f"applies to {', '.join(c['applies_to'])} · found by {found}\n\n```\n{c['text']}\n```\n")
md.append("\n---\n\n## Appendix: the verdict rules Reed was given (latest run)\n\n" + prompt)
(EV / "verdict_audit_pack.md").write_text("\n".join(md), encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
print(len(items), "items;", sum(len(i["clauses_shown"]) for i in items), "clauses;",
      round((EV / "verdict_audit_pack.md").stat().st_size / 1024), "KB")
