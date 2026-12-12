"""Split a long regulatory question into short search queries, one per requirement.

Why: the reranker gives one score per (question, clause). A question that asks
for three things scores a clause that answers one of them only middling, and
long questions get cut off. Searching each part on its own, and letting the
parts take turns in the results (search.py, parts=), gives every part a slot.

The split is done once per question by Reed (Haiku 5.5: cheap and fast) and
saved in data/eval/query_parts.json, keyed by the question text, so searches
never call Reed again. Each call is also cached by llm.py.

With --roles, each part also gets a role (demand / detail of N / follows from N)
and the split sees the APL passage the question was written from. These parts
are saved in data/eval/question_parts.json and drive both the search and the
verdict, so every check judges the same structure (and Alex can edit them).

    python readily/split_query.py --set data/eval/hospice_retrieval.json --dry-run
    python readily/split_query.py --set data/eval/hospice_retrieval.json
    python readily/split_query.py --roles --set data/eval/hospice_retrieval.json --dry-run
"""
from __future__ import annotations

import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from llm import Reed, PRICES  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "eval" / "query_parts.json"
PARTS_STORE = ROOT / "data" / "eval" / "question_parts.json"
QUESTIONNAIRE = ROOT / "data" / "questionnaire" / "questions.json"
MODEL = "haiku-5-5"

SYSTEM = """You turn a regulator's question into short search queries for finding the clauses of a health plan's policies and procedures (P&Ps) that answer it.

Split the question into its separate requirements and write one query per requirement:
- One short, plain sentence (about 8 to 25 words) stating what the policy would have to say.
- Keep the specific terms, numbers, time limits, forms and named documents exactly (for example "five calendar days", "single case agreement", "Notice of Election", "service intensity add-on").
- Drop framing that is not a requirement: "Does the P&P state (that)", "under existing Contract requirements and state law", "per Medicare policy", APL or manual citations, "(P&P may include examples provided in APL)".
- Background sentences that define something the plan must follow (for example how benefit periods are counted) are requirements too.
- Do not add anything the question does not ask, and do not merge two requirements into one query.
- A question with a single requirement gets a single query.

Return between 1 and 6 queries, in the order they appear in the question."""

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["parts"],
          "properties": {"parts": {"type": "array", "items": {"type": "string"}}}}


SYSTEM_ROLES = """You split a regulator's question into its parts. Each part is used twice: it is searched for in a health plan's policies and procedures (P&Ps), and it is then judged met or not met against the clauses found.

You may also be given the passage of the DHCS guidance letter (APL) the question was written from, with its section heading and any list it refers to. Use it only to understand the question: what a phrase refers to, and whether a sentence is a new demand or a consequence of the one before. Never add a demand the question itself does not make.

Each part:
- text: one plain sentence (about 8 to 30 words) stating what the policy would have to say. Keep specific terms, numbers, time limits, forms and named documents exactly. Drop framing that is not a requirement: "Does the P&P state (that)", "under existing Contract requirements and state law", APL or manual citations, "(P&P may include examples provided in APL)".
- Keep a condition, exception or limit in the same part as the thing it qualifies: "MCPs may require an in-network provider unless the service is not available in-network" is one part.
- If the question refers to a list that is printed in the passage ("the listed services"), write the list items into the part, in short form, so the part can be judged without the passage.
- role and of:
  - "demand": a separate thing the policy must say. of is 0.
  - "detail": a specific of an earlier part that a policy could state or leave out on its own (a time limit, a document, a group of members). of is that part's number.
  - "follows": a consequence or restatement of an earlier part that adds no new obligation ("therefore, MCPs follow the same standard"). of is that part's number.
- Background sentences that define something the plan must follow (for example how benefit periods are counted) are demands. Sentences that only explain why are not parts.
- Do not merge two demands into one part, and do not split where a policy could not state one part without the other.

Return between 1 and 6 parts, in the order they appear in the question. Parts are numbered from 1 in that order."""

SCHEMA_ROLES = {
    "type": "object", "additionalProperties": False, "required": ["parts"],
    "properties": {"parts": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["text", "role", "of"],
        "properties": {"text": {"type": "string"},
                       "role": {"type": "string", "enum": ["demand", "detail", "follows"]},
                       "of": {"type": "integer"}}}}},
}


def _key(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("\u2019", "'")).strip().lower()


def passages_by_text() -> dict:
    """Question text -> the APL passage it was written from (readily/apl.py), for
    questionnaire items whose reference names an APL we hold."""
    from apl import load as load_apl
    if not QUESTIONNAIRE.exists():
        return {}
    psg = load_apl()
    out = {}
    for q in json.loads(QUESTIONNAIRE.read_text(encoding="utf-8")):
        p = psg.get(str(q["n"]))
        if p and p.get("found"):
            out[_key(q["text"])] = {**p, "document": "APL 25-008"}
    return out


def passage_block(p: dict | None) -> str:
    """The APL passage as it is shown to Reed (split and verdict use the same block)."""
    if not p:
        return ""
    pages = "-".join(str(x) for x in (p["pages"][0], p["pages"][-1])) if len(p["pages"]) > 1 else str(p["pages"][0])
    body = [p["passage"].strip()] if p["passage"].strip() else []
    if p.get("list"):
        body.append("<list>\n" + "\n".join(x.strip() for x in p["list"]) + "\n</list>")
    return (f'<apl_passage document="{p.get("document", "")}" pages="{pages}" heading="{p["heading"]}">\n'
            + "\n".join(body) + "\n</apl_passage>")


def roles_input(question: str, passage: dict | None) -> str:
    blk = passage_block(passage)
    return f"<question>\n{question.strip()}\n</question>" + (f"\n{blk}" if blk else "")


def load_parts() -> dict:
    """Question text -> [{text, role, of}] (the --roles split)."""
    return json.loads(PARTS_STORE.read_text(encoding="utf-8")) if PARTS_STORE.exists() else {}


def queries(parts) -> list[str]:
    """Search queries from either form of stored parts."""
    return [p["text"] if isinstance(p, dict) else p for p in parts or []]


def questions(paths):
    for path in paths:
        ev = json.loads(Path(path).read_text(encoding="utf-8"))
        for q in ev["questions"] + ev.get("expected_gaps", []):
            yield q["text"]


def load() -> dict:
    return json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", action="append", required=True)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--roles", action="store_true", help="parts with roles, using the APL passage")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.roles:
        return main_roles(a)
    store = load()
    todo = [t for t in dict.fromkeys(questions(a.set)) if t not in store]
    if a.dry_run:
        # rough: ~4 characters per token, +30% for the newer tokenizer; ~600 output tokens incl. thinking
        p = PRICES[a.model]
        est = sum(((len(SYSTEM) + len(t)) / 4 * 1.3 * p["in"] + 600 * p["out"]) / 1e6 for t in todo)
        print(f"{len(todo)} questions to split on {a.model}: about ${est:.3f}")
        return
    reed = Reed(a.model, a.effort)
    for n, t in enumerate(todo, 1):
        r = reed.call("split", SYSTEM, t, SCHEMA)
        store[t] = r["parsed"]["parts"]
        print(f"{n}/{len(todo)}  {len(store[t])} parts  ${r['cost_usd']:.5f}  | {t[:70]}")
        STORE.write_text(json.dumps(store, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"spent ${reed.spent:.4f}")


def main_roles(a):
    store, psg = load_parts(), passages_by_text()
    todo = [t for t in dict.fromkeys(questions(a.set)) if t not in store]
    inputs = {t: roles_input(t, psg.get(_key(t))) for t in todo}
    if a.dry_run:
        p = PRICES[a.model]
        est = sum(((len(SYSTEM_ROLES) + len(u)) / 4 * 1.3 * p["in"] + 800 * p["out"]) / 1e6 for u in inputs.values())
        print(f"{len(todo)} questions to split on {a.model} "
              f"({sum('<apl_passage' in u for u in inputs.values())} with an APL passage): about ${est:.3f}")
        return
    reed = Reed(a.model, a.effort)
    for n, t in enumerate(todo, 1):
        parts, cost = split_roles(reed, t, psg.get(_key(t)), store)
        print(f"{n}/{len(todo)}  {len(parts)} parts  ${cost:.5f}  | {t[:70]}")
    print(f"spent ${reed.spent:.4f}")


def split_roles(reed, question: str, passage: dict | None, store: dict,
                save_to: Path | None = PARTS_STORE) -> tuple[list[dict], float]:
    """Split one question into parts with roles, put it in the store, return (parts, cost).
    The store is written to save_to (the test-set store by default; None writes nothing)."""
    r = reed.call("split.roles", SYSTEM_ROLES, roles_input(question, passage), SCHEMA_ROLES)
    parts = r["parsed"]["parts"]
    for k, x in enumerate(parts, 1):     # a role must point back to an earlier part
        if x["role"] == "demand" or not (1 <= x["of"] < k):
            x["role"], x["of"] = "demand", 0
    store[question] = parts
    if save_to:
        save_to.write_text(json.dumps(store, indent=1, ensure_ascii=False), encoding="utf-8")
    return parts, r["cost_usd"]


if __name__ == "__main__":
    main()
