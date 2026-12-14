"""Builds the verdict request for one requirement: the fixed instructions
(prompts/verdict_system.md), the requirement, the clauses search found, and the
definitions of terms those clauses use. Local and free: nothing is sent here.

    python readily/verdict_prompt.py "Does the P&P state ...?" [--source "APL 25-008 p1"] [--program hospice]

prints the full request and a rough size, so the prompt can be checked before
anything is billed.
"""
import argparse, html, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

HERE = Path(__file__).parent
SYSTEM = (HERE / "prompts" / "verdict_system.md").read_text(encoding="utf-8")
MAX_DEFINITIONS = 60   # a safety cap; a question's clauses use about 15-30 terms

STATUS = ["met", "conflict", "not_met"]
VERDICT = ["covered", "partial", "conflict", "not_covered"]

# The answer's shape. Quotes are checked against the clause text in code.
SCHEMA = {
    "type": "object",
    "properties": {
        "elements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "element": {"type": "string", "description": "one separate demand of the requirement"},
                    "status": {"type": "string", "enum": STATUS},
                    "clause_id": {"type": "string", "description": "id of the clause quoted; empty if not_met"},
                    "quote": {"type": "string", "description": "exact words from that clause; empty if not_met"},
                    "note": {"type": "string", "description": "why, in one sentence"},
                    "general": {"type": "boolean",
                                "description": "true if the quoted clause covers a broader group and does not name the service or program"},
                },
                "required": ["element", "status", "clause_id", "quote", "note", "general"],
                "additionalProperties": False,
            },
        },
        "verdict": {"type": "string", "enum": VERDICT},
        "explanation": {"type": "string"},
        "look_in": {"type": "array", "items": {"type": "string"},
                    "description": "policy numbers that shown clauses point to for missing detail"},
    },
    "required": ["elements", "verdict", "explanation", "look_in"],
    "additionalProperties": False,
}


# Lenient mode (readily/prompts/verdict_system_lenient.md): an element may be shown by up
# to three related clauses together, and Reed reports a split that changed the meaning.
# The relatedness of the cited policies and every quote are checked in code (verdict.check).
SYSTEM_LENIENT = (HERE / "prompts" / "verdict_system_lenient.md").read_text(encoding="utf-8")
MAX_CITATIONS = 3
SCHEMA_LENIENT = {
    "type": "object",
    "properties": {
        "split_problem": {"type": "string",
                          "description": "how the given elements change the requirement's meaning; empty if they do not"},
        "elements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "element": {"type": "string", "description": "one separate demand of the requirement"},
                    "status": {"type": "string", "enum": STATUS},
                    "citations": {
                        "type": "array",
                        "description": f"the clauses that show it, at most {MAX_CITATIONS}; empty if not_met",
                        "items": {
                            "type": "object",
                            "properties": {
                                "clause_id": {"type": "string"},
                                "quote": {"type": "string", "description": "exact words from that clause"},
                            },
                            "required": ["clause_id", "quote"],
                            "additionalProperties": False,
                        },
                    },
                    "note": {"type": "string", "description": "why, in one or two sentences; what each citation shows"},
                    "general": {"type": "boolean",
                                "description": "true if a cited clause covers a broader group and does not name the service or program"},
                },
                "required": ["element", "status", "citations", "note", "general"],
                "additionalProperties": False,
            },
        },
        "verdict": {"type": "string", "enum": VERDICT},
        "explanation": {"type": "string"},
        "look_in": {"type": "array", "items": {"type": "string"},
                    "description": "policy numbers that shown clauses point to for missing detail"},
    },
    "required": ["split_problem", "elements", "verdict", "explanation", "look_in"],
    "additionalProperties": False,
}
MODES = {"strict": (SYSTEM, SCHEMA), "lenient": (SYSTEM_LENIENT, SCHEMA_LENIENT)}


class Definitions:
    def __init__(self, data_dir="data/policies", terms=None):
        """terms: where the defined terms come from: a function that returns the library's
        current DefinedTerms (the library in the database: search_pg.PgSearcher.defined_terms,
        so a policy added since is seen), or a DefinedTerms; else the library's files in data_dir."""
        from defined_terms import DefinedTerms
        self._terms = terms or DefinedTerms(data_dir)

    @property
    def terms(self):
        return self._terms() if callable(self._terms) else self._terms

    def for_hits(self, hits, policies, requirement: str = "", found=()) -> list[dict]:
        """Every defined term the shown clauses use, and every one the requirement
        names, with its definition: the clause's own P&P's definition, or the
        Medi-Cal Glossary of Terms (AA.1000) when the P&P does not define the term
        (defined_terms.py). Terms the requirement names come first, so a cap
        never drops them. The same wording found through two P&Ps is shown once.
        Each gets a clause-like id (GG.1503:def:Hospice Care) so Reed can quote it."""
        out, seen = [], set()
        terms = self.terms   # one library for the whole answer
        for pol in dict.fromkeys(h["policy"] for h in hits):
            text = "\n".join(h["text"] for h in hits if h["policy"] == pol)
            for d in terms.find(pol, text, also=requirement):
                key = (d["term"].lower(), " ".join(d["definition"].split()))
                if key in seen:
                    continue
                seen.add(key)
                src = policies.get(d["policy"]) or terms.policies.get(d["policy"]) or {}
                out.append({"id": f"{d['policy']}:def:{d['term']}", "term": d["term"], "policy": d["policy"],
                            "title": src.get("title", ""), "pages": d["pages"], "definition": d["definition"],
                            "source": d["source"], "in_requirement": d["in_also"]})
        out.sort(key=lambda d: not d["in_requirement"])   # stable: otherwise in clause order
        # found: definitions the search found by what they say (search.definitions), shown
        # even when no shown clause uses the term. Cited through a P&P among the shown
        # clauses if one defines it, else the glossary (AA.1000), else the first that does.
        shown_pols = list(dict.fromkeys(h["policy"] for h in hits))
        extra = []
        for r in found:
            key = (r["term"].lower(), " ".join(r["definition"].split()))
            if key in seen:
                continue
            seen.add(key)
            uses = {u["policy"]: u for u in r["used_by"]}
            pol = next((p for p in shown_pols if p in uses), None) or \
                ("AA.1000" if "AA.1000" in uses else r["used_by"][0]["policy"])
            u = uses[pol]
            src = policies.get(pol) or terms.policies.get(pol) or {}
            extra.append({"id": f"{pol}:def:{r['term']}", "term": r["term"], "policy": pol,
                          "title": src.get("title", ""), "pages": [u["page_start"], u["page_end"]],
                          "definition": r["definition"], "source": "search", "in_requirement": False,
                          "meaning": r.get("meaning")})
        return extra + out[:MAX_DEFINITIONS - len(extra)]


SECOND_LOOK = ("This is a second look. Clauses from the policies you listed in look_in have "
               "been added (marked found_in). Decide again using all clauses, and leave look_in empty.")


def element_tag(n: int, e) -> str:
    """A stored element: plain text (ECM rules) or {text, role, of} (questionnaire parts)."""
    if isinstance(e, str):
        return f'<element n="{n}">{e.strip()}</element>'
    of = f' of="{e["of"]}"' if e.get("role") in ("detail", "follows") else ""
    return f'<element n="{n}" role="{e.get("role", "demand")}"{of}>{e["text"].strip()}</element>'


def user_message(requirement: str, source: str, hits: list[dict], defs: list[dict],
                 second_look: bool = False, elements=None, passage: dict | None = None) -> str:
    from split_query import passage_block
    parts = [f'<requirement source="{source}">\n{requirement.strip()}\n</requirement>']
    if passage:
        parts.append(passage_block(passage))
    if elements:
        parts.append(f'<elements count="{len(elements)}">')
        parts += [element_tag(n, e) for n, e in enumerate(elements, 1)]
        parts.append("</elements>")
    parts.append("<clauses>")
    for h in hits:
        pages = f"{h['pages'][0]}" if h["pages"][0] == h["pages"][1] else f"{h['pages'][0]}-{h['pages'][1]}"
        near = {"neighbour": f' neighbour_of="{h.get("via")}"',
                "look_in": f' found_in="{h.get("via")}"'}.get(h.get("how"), "")
        head = f' under="{html.escape(h["heading"], quote=True)}"' if h.get("heading") else ""
        parts.append(f'<clause id="{h["id"]}" policy_title="{h["title"]}" pages="{pages}"{head}{near}>\n'
                     f'{h["text"].strip()}\n</clause>')
    parts.append("</clauses>")
    if defs:
        parts.append("<definitions>")
        parts += [f'<definition id="{html.escape(d["id"], quote=True)}" term="{d["term"]}" policy="{d["policy"]}"'
                  f' pages="{d["pages"][0]}">{d["definition"]}</definition>' for d in defs]
        parts.append("</definitions>")
    if second_look:
        parts.append(f"<note>{SECOND_LOOK}</note>")
    return "\n".join(parts)


def build(searcher, defs: Definitions, requirement: str, source: str = "", aliases=(), program=None,
          whole_words=None):
    from search import READ_WHOLE_WORDS
    hits = searcher.search(requirement, k=8, aliases=aliases, program=program)
    hits = searcher.read_whole(hits, whole_words or READ_WHOLE_WORDS)
    return hits, user_message(requirement, source, hits, defs.for_hits(hits, searcher.policies, requirement))


def main():
    from search import Searcher, PROGRAMS
    ap = argparse.ArgumentParser()
    ap.add_argument("requirement")
    ap.add_argument("--source", default="")
    ap.add_argument("--alias", action="append", default=[])
    ap.add_argument("--program", choices=sorted(PROGRAMS))
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    hits, user = build(Searcher(), Definitions(), a.requirement, a.source, a.alias, a.program)
    print("=== SYSTEM ===\n" + SYSTEM + "\n=== USER ===\n" + user)
    print(f"\n~{len(SYSTEM) // 4} + ~{len(user) // 4} tokens in (rough: characters / 4); "
          f"{len(hits)} clauses")


if __name__ == "__main__":
    main()
