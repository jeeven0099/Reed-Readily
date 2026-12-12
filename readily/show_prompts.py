"""Shows the exact requests the questionnaire pipeline would send for chosen test
items, without sending anything and without loading the search models:

  1. the split request (Haiku): instructions + question + APL passage
  2. the verdict request (Sonnet): instructions + requirement + APL passage +
     elements with roles + clauses + definitions

The clauses are the ones the last verdict run showed for that item
(data/eval/verdict_results.<model>.json), so the preview matches what search finds.
The elements are the saved split (data/eval/question_parts.json) when it exists;
otherwise hand-written EXAMPLE parts, marked as such, stand in for it.

    python readily/show_prompts.py H25 H55 [--out data/eval/prompt_preview.md]
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_index import read_jsonl                                      # noqa: E402
from split_query import SYSTEM_ROLES, roles_input, load_parts           # noqa: E402
from verdict_prompt import SYSTEM, Definitions, user_message            # noqa: E402
from apl import load as load_apl                                        # noqa: E402

# Stand-ins until Haiku has split these questions with roles. Written by hand to
# show the format; the real parts come from the billed split.
EXAMPLE_PARTS = {
    25: [
        {"text": "Upon a Member's election of hospice, the plan must ensure provision of and payment for "
                 "these hospice services from a hospice Provider: nursing; physical, occupational and "
                 "speech-language therapy; medical social services; home health aide and homemaker; "
                 "medical supplies and appliances; drugs and biologicals; physician services; counseling "
                 "including bereavement; continuous nursing during crises; inpatient respite care; "
                 "short-term inpatient care for pain or symptom control; any other palliative item or "
                 "service in the plan of care.", "role": "demand", "of": 0},
        {"text": "The plan may require the Member to use an in-Network hospice Provider unless Medically "
                 "Necessary services are not available in-Network.", "role": "demand", "of": 0},
    ],
    55: [
        {"text": "The plan does not require Prior Authorization for hospice services, except for inpatient "
                 "admissions, as in the Medi-Cal Fee-For-Service program.", "role": "demand", "of": 0},
        {"text": "The plan follows the same Utilization Review standards as Medi-Cal Fee-For-Service, as "
                 "required by federal law.", "role": "follows", "of": 1},
    ],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("items", nargs="+", help="hospice test item ids, e.g. H25 H55")
    ap.add_argument("--model", default="sonnet-5-5", help="whose saved clauses to use")
    ap.add_argument("--out", default="data/eval/prompt_preview.md")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    chunks = {c["id"]: c for c in read_jsonl(Path("data/policies/chunks.jsonl"))}
    policies = {p["policy"]: p for p in read_jsonl(Path("data/policies/policies.jsonl"))}
    results = {r["id"]: r for r in json.load(open(f"data/eval/verdict_results.{a.model}.json", encoding="utf-8"))}
    questions = {q["n"]: q for q in json.load(open("data/questionnaire/questions.json", encoding="utf-8"))}
    passages, saved, defs = load_apl(), load_parts(), Definitions()

    out = [f"# Prompt preview: {', '.join(a.items)}\n",
           "Nothing here was sent. Clauses are those the last verdict run showed for each item.\n",
           "## Split instructions (Haiku, the same for every question)\n", "```", SYSTEM_ROLES, "```\n",
           "## Verdict instructions (Sonnet, the same for every question)\n", "```", SYSTEM, "```\n"]
    for iid in a.items:
        n = int(iid.lstrip("H"))
        q, r = questions[n], results[iid]
        p = passages.get(str(n))
        p = {**p, "document": "APL 25-008"} if p and p.get("found") else None
        parts = saved.get(q["text"]) or saved.get(r["requirement"])
        note = "saved split" if parts else "EXAMPLE parts written by hand; Haiku has not split this yet"
        parts = parts or EXAMPLE_PARTS.get(n)
        hits = []
        for c in r["clauses"]:
            ch = chunks[c["id"]]
            hits.append({"id": ch["id"], "policy": ch["policy"], "title": policies[ch["policy"]].get("title"),
                         "pages": [ch["page_start"], ch["page_end"]], "text": ch["text"],
                         "how": c.get("how"), "via": c.get("via")})
        split_user = roles_input(q["text"], p)
        verdict_user = user_message(r["requirement"], r["source"], hits, defs.for_hits(hits, policies, r["requirement"]),
                                    False, parts, p)
        out += [f"## {iid} ({q['reference']})\n",
                f"### Split request: question + APL passage (~{len(split_user) // 4} tokens + instructions)\n",
                "```xml", split_user, "```\n",
                f"### Verdict request (~{len(verdict_user) // 4} tokens + instructions); elements: {note}\n",
                "```xml", verdict_user, "```\n"]
        print(f"{iid}: split ~{len(split_user) // 4} tokens, verdict ~{len(verdict_user) // 4} tokens, "
              f"{len(hits)} clauses, elements = {note}")
    Path(a.out).write_text("\n".join(out), encoding="utf-8")
    print(f"written to {a.out}")


if __name__ == "__main__":
    main()
