"""Decides whether the policies meet one requirement, with quotes.

  1. search finds ~12 clauses (top 8 + neighbours); each is widened to the largest
     whole part of its policy item within 400 words (search.read_whole), so Reed
     reads complete items, lists and tables -> first request to Reed
  2. if the verdict is not "covered" and Reed names policies that the shown
     clauses point to for the missing detail (look_in, e.g. GG.1508), search
     inside those policies (3 clauses each, at most 2 policies) and ask once
     more with everything shown. One extra request, only when needed.
  3. every quote is checked against the clause it claims to come from; an
     element whose quote is not in that clause is counted as not met
  4. the verdict is recomputed from the elements, so it always follows the rules

    python readily/verdict.py "Does the P&P state ...?" [--program ECM] [--model sonnet-5-5]
    python readily/verdict.py "..." --dry-run [--fake-look-in GG.1508]   # shows the requests, sends nothing
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from verdict_prompt import MODES, MAX_CITATIONS, Definitions, user_message  # noqa: E402
from search import READ_WHOLE_WORDS, PROGRAMS  # noqa: E402

LOOK_IN_MAX = 2        # policies searched on a second look
LOOK_IN_CLAUSES = 3    # clauses taken from each


def _norm(t: str) -> str:
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", t).strip().lower()


POLICY_NO = re.compile(r"\b[A-Z]{2}\.\d{4}\b")
GLOSSARY = "AA.1000"


def unrelated(cits: list[dict]) -> str:
    """Lenient mode: several verified citations may show one element together only if
    their policies are related. Two policies are related when they are the same policy,
    one is the glossary (AA.1000), a cited text of one names the other by number, or both
    titles belong to the same program (search.PROGRAMS). Every policy must be linked to
    the others through such relations. Returns "" when they are, else the reason."""
    pols = list(dict.fromkeys(c["policy"] for c in cits if c.get("policy")))
    if len(pols) < 2:
        return ""
    title = {c["policy"]: c.get("title") or "" for c in cits}
    names = {p: set() for p in pols}   # policy -> policy numbers its cited texts name
    for c in cits:
        names[c["policy"]] |= set(POLICY_NO.findall(c.get("_text", "")))

    def related(a, b):
        return (GLOSSARY in (a, b) or b in names[a] or a in names[b]
                or any(re.search(pat, title[a], re.I) and re.search(pat, title[b], re.I)
                       for pat in PROGRAMS.values()))

    linked, todo = {pols[0]}, set(pols[1:])
    grew = True
    while todo and grew:
        grew = False
        for p in sorted(todo):
            if any(related(p, q) for q in linked):
                linked.add(p)
                todo.discard(p)
                grew = True
    return f"combined from unrelated policies ({' + '.join(pols)})" if todo else ""


def overall(statuses: list[str]) -> str:
    if not statuses:
        return "not_covered"
    if "conflict" in statuses:
        return "conflict"
    if all(s == "met" for s in statuses):
        return "covered"
    return "partial" if "met" in statuses else "not_covered"


def _text(el) -> str:
    return el["text"] if isinstance(el, dict) else el


def align(answered: list[dict], stored: list) -> tuple[list[dict], list[str]]:
    """Put the model's answers in the order of the stored elements. A stored element the
    model did not answer is counted as not met; an answer for an element that is not in
    the list is kept but noted. Stored elements are text or {text, role, of}; the role is
    copied onto the answer. Returns (elements, problems)."""
    by_text = {}
    for e in answered:
        by_text.setdefault(_norm(e["element"]), e)
    out, problems, used = [], [], set()
    for k, item in enumerate(stored):
        el = _text(item)
        role = {"role": item.get("role", "demand"), "of": item.get("of", 0)} if isinstance(item, dict) else {}
        e = by_text.get(_norm(el))
        if e is None and k < len(answered) and len(answered) == len(stored):
            e = answered[k]          # same count, wording changed slightly: match by position
        if e is None or id(e) in used:
            problems.append(f"not answered: {el}")
            out.append({"element": el, "status": "not_met", "clause_id": "", "quote": "",
                        "note": "the model did not answer this element", "general": False, **role})
            continue
        used.add(id(e))
        out.append({**e, "element": el, **role})
    for e in answered:
        if id(e) not in used:
            problems.append(f"extra element: {e['element']}")
            out.append({**e, "extra": True})
    return out, problems


def check(parsed: dict, hits: list[dict], stored_elements=None, defs=None) -> dict:
    """Verify quotes, recompute the verdict, attach citations. defs: the definitions
    shown; a quote from one is verified against the definition text."""
    by_id = {h["id"]: h for h in hits}
    for d in defs or []:
        by_id.setdefault(d["id"], {"id": d["id"], "text": d["definition"], "policy": d["policy"],
                                   "title": d["title"], "pages": d["pages"]})
    element_problems = []
    if stored_elements:
        parsed = {**parsed}
        parsed["elements"], element_problems = align(parsed["elements"], stored_elements)

    def find(cid):
        # Sub-items (GG.1354:II.G.1) live inside their clause (GG.1354:II.G); fall back to it.
        if cid and cid not in by_id and "#" in cid:
            cid = cid.split("#")[0]
        while cid and cid not in by_id and "." in cid.split(":")[-1]:
            cid = cid.rsplit(".", 1)[0]
        if cid and cid not in by_id:   # a sub-item cited by its own id inside a shown part
            for h in by_id.values():
                if any(m["id"] == cid for m in (h.get("members") or [])):
                    return h["id"], h
        return cid, by_id.get(cid)

    def from_heading(cited, quote):
        # A parent's lead-in (FF.2003:III.F) is shown only as the `under` heading of its
        # sub-items; a quote from it is checked against that heading.
        for h in hits:
            if (h["id"].startswith(cited + ".") or h["id"] == cited) and h.get("heading") \
                    and _norm(quote) in _norm(h["heading"]):
                return {**h, "id": cited, "text": h["heading"]}
        return None

    def cite(c):
        """Verify one {clause_id, quote}: returns it with quote_verified, and when verified
        the clause's policy, title, pages (and the sub-item it comes from)."""
        c = {"clause_id": c["clause_id"], "quote": c["quote"]}
        cid, h = find(c["clause_id"])
        if h and cid != c["clause_id"]:
            c["cited_as"], c["clause_id"] = c["clause_id"], cid
        ok = bool(h and c["quote"].strip() and _norm(c["quote"]) in _norm(h["text"]))
        if not ok and c["quote"].strip():
            hh = from_heading(c["clause_id"], c["quote"])
            if hh:
                ok, h = True, hh
                c.pop("cited_as", None)
        c["quote_verified"] = ok
        if ok:
            c["policy"], c["title"], c["pages"] = h["policy"], h["title"], h["pages"]
            c["_text"] = h["text"]
            # a whole part: trace the quote to the sub-item and page it comes from
            m = next((m for m in (h.get("members") or []) if _norm(c["quote"]) in _norm(m["text"])), None)
            if m:
                c["part_id"], c["pages"] = m["id"], m["pages"]
        return c

    lenient = "split_problem" in parsed
    elements = []
    for e in parsed["elements"]:
        e = dict(e)
        if e["status"] == "not_met":
            e["general"] = False
            if lenient:
                e["citations"], e["clause_id"], e["quote"] = [], "", ""
        if e["status"] in ("met", "conflict") and not lenient:
            c = cite(e)
            c.pop("_text", None)
            e.update(c)
            if not c["quote_verified"]:
                e["claimed_status"], e["status"] = e["status"], "not_met"
                e["note"] = "quote not found in the cited clause; " + e["note"]
        elif e["status"] in ("met", "conflict"):
            cits = [cite(c) for c in e.get("citations") or []]
            problem = ("no citation given" if not cits else
                       f"more than {MAX_CITATIONS} citations" if len(cits) > MAX_CITATIONS else
                       "quote not found in the cited clause" if not all(c["quote_verified"] for c in cits) else
                       unrelated(cits))
            first = cits[0] if cits else {"clause_id": "", "quote": ""}
            e["clause_id"], e["quote"] = first["clause_id"], first["quote"]
            e["quote_verified"] = bool(cits) and all(c["quote_verified"] for c in cits)
            if e["quote_verified"]:
                e.update({k: first[k] for k in ("policy", "title", "pages", "part_id") if k in first})
            e["citations"] = cits
            if problem:
                e["claimed_status"], e["status"] = e["status"], "not_met"
                e["note"] = problem + "; " + e["note"]
                e["unrelated"] = problem.startswith("combined from unrelated")
        elements.append(e)
    if lenient:
        # A detail is a specific of its parent: when both are met, their citations must
        # come from related policies too, or the detail could describe another activity.
        for e in elements:
            k = e.get("of", 0)
            if e.get("role") == "detail" and e["status"] == "met" and 1 <= k <= len(elements):
                parent = elements[k - 1]
                if parent["status"] in ("met", "conflict") and parent.get("citations"):
                    problem = unrelated(parent["citations"] + e["citations"])
                    if problem:
                        e["claimed_status"], e["status"], e["unrelated"] = e["status"], "not_met", True
                        e["note"] = f"{problem} (with element {k}); " + e["note"]
        for e in elements:
            for c in e.get("citations") or []:
                c.pop("_text", None)
    # A "follows" element restates its parent and adds no obligation: when the parent is
    # met and no clause sets a different standard for it (conflict), it is met with the
    # parent's citation. Not when Reed reports that the split changed the meaning.
    for e in elements if not parsed.get("split_problem") else []:
        k = e.get("of", 0)
        if e.get("role") == "follows" and e["status"] == "not_met" and 1 <= k <= len(elements):
            parent = elements[k - 1]
            if parent["status"] == "met":
                e["claimed_status"] = e["status"]
                e.update({x: parent.get(x) for x in ("clause_id", "quote", "policy", "title", "pages", "general",
                                                     "citations") if x in parent})
                e["status"], e["quote_verified"] = "met", parent.get("quote_verified")
                e["note"] = f"follows from element {k}, which is met; " + e["note"]
    verdict = overall([e["status"] for e in elements])
    return {
        "verdict": verdict,
        "model_verdict": parsed["verdict"],
        "answer": "Yes" if verdict == "covered" else "No",
        "explanation": parsed["explanation"],
        "elements": elements,
        "element_problems": element_problems,
        "general_only": [e["element"] for e in elements if e["status"] == "met" and e.get("general")],
        "citations": [{k: c.get(k) for k in ("clause_id", "part_id", "policy", "title", "pages", "quote")}
                      | {"general": e.get("general")}
                      for e in elements if e["status"] in ("met", "conflict")
                      for c in (e.get("citations") if lenient else [e])],
        **({"split_problem": parsed["split_problem"],
            "combined": sum(len(e.get("citations") or []) > 1 for e in elements if e["status"] != "not_met"),
            "unrelated_blocked": sum(bool(e.get("unrelated")) for e in elements)} if lenient else {}),
    }


class Judge:
    def __init__(self, searcher, reed=None, defs=None, whole_words=READ_WHOLE_WORDS, link=True,
                 search_defs=False, mode="strict"):
        """whole_words: Reed reads whole policy parts up to this many words around
        each found clause (search.read_whole); None shows the found clauses alone.
        link: also read the matching Policy <-> Procedure item (search `link`).
        search_defs: also search the definitions themselves (search.definitions) with the
        requirement and each of its parts, and show the ones found."""
        self.s, self.reed = searcher, reed
        # a searcher over the database brings its own library's definitions (search_pg.PgSearcher)
        self.defs = defs or (Definitions(terms=searcher.defined_terms) if hasattr(searcher, "defined_terms")
                             else Definitions())
        self.whole = whole_words
        self.link = link
        self.search_defs = search_defs
        self.found_defs = []
        self.mode = mode
        self.system, self.schema = MODES[mode]

    def _find_defs(self, requirement, elements, aliases):
        """Definitions found by what they say, for the requirement and each part: best first,
        one per definition wording, at most DEF_K."""
        from search import DEF_K
        texts = [requirement] + [e if isinstance(e, str) else e["text"] for e in elements or []]
        best = {}
        for t in texts:
            for r in self.s.definitions(t, aliases=aliases):
                key = (r["term"].lower(), " ".join(r["definition"].split()))
                if key not in best or r["meaning"] > best[key]["meaning"]:
                    best[key] = r
        return sorted(best.values(), key=lambda r: -r["meaning"])[:DEF_K]

    def _parts(self, hits):
        if self.whole:
            return self.s.read_whole(hits, self.whole)
        # a windows-index unit lists its clauses by id only; show it as one clause
        return [{**h, "members": None} if h.get("members") and not isinstance(h["members"][0], dict)
                else h for h in hits]

    def _ask(self, step, requirement, source, hits, second, elements=None, passage=None):
        defs = self.defs.for_hits(hits, self.s.policies, requirement, found=self.found_defs)
        user = user_message(requirement, source, hits, defs, second, elements, passage)
        self.last_defs = defs
        if self.reed is None:  # dry run
            return user, None
        return user, self.reed.call(step, self.system, user, self.schema)

    def run(self, requirement, source="", aliases=(), program=None, step="verdict",
            fake_look_in=None, elements=None, passage=None) -> dict:
        """elements: the requirement's stored parts. When given, Reed judges exactly
        these instead of splitting the requirement itself, so repeat checks compare.
        passage: the APL passage the question was written from (readily/apl.py)."""
        top = self.s.search(requirement, k=8, aliases=aliases, program=program, link=self.link)
        self.found_defs = self._find_defs(requirement, elements, aliases) if self.search_defs else []
        hits = self._parts(top)
        user1, r1 = self._ask(step, requirement, source, hits, False, elements, passage)
        final_defs = self.last_defs
        rounds = [{"user": user1, "response": r1}]
        look = fake_look_in if fake_look_in is not None else (r1["parsed"]["look_in"] if r1 else [])
        first_verdict = r1["parsed"]["verdict"] if r1 else None
        final_hits, final = hits, r1
        look = [p for p in dict.fromkeys(look) if p in self.s.policies][:LOOK_IN_MAX]
        if look and first_verdict != "covered":
            shown = {h["id"] for h in top} | {m["id"] for h in hits for m in h.get("members") or []}
            extra = []
            for pol in look:
                found = [h for h in self.s.search(requirement, k=LOOK_IN_CLAUSES + 5, aliases=aliases,
                                                  policies=[pol], neighbours=False)
                         if h["policy"] == pol and h["id"] not in shown][:LOOK_IN_CLAUSES]
                for h in found:
                    h["how"], h["via"] = "look_in", pol
                    shown.add(h["id"])
                extra += found
            if extra:
                final_hits = self._parts(top + extra)
                user2, r2 = self._ask(step + ".2", requirement, source, final_hits, True, elements, passage)
                rounds.append({"user": user2, "response": r2, "looked_in": look})
                final, final_defs = r2, self.last_defs
        out = {"requirement": requirement, "source": source, "rounds": len(rounds),
               "looked_in": rounds[1]["looked_in"] if len(rounds) > 1 else [],
               "clauses_shown": [h["id"] for h in final_hits],
               "clauses": [{"id": h["id"], "how": h.get("how"), "via": h.get("via"),
                            "found": h.get("found"), "heading": h.get("heading"), "pages": h["pages"],
                            "text": h["text"]} for h in final_hits],
               "definitions": [{k: d[k] for k in ("id", "pages", "definition", "source", "meaning") if k in d}
                               for d in final_defs],
               "words_read": sum(len(h["text"].split()) for h in final_hits),
               "cost_usd": round(sum(r["response"]["cost_usd"] for r in rounds
                                     if r["response"] and not r["response"]["cached"]), 4)}
        if final:
            out.update(check(final["parsed"], final_hits, elements, final_defs))
        else:
            out["requests"] = [r["user"] for r in rounds]
        return out


def main():
    from search import PROGRAMS
    import search_pg
    ap = argparse.ArgumentParser()
    ap.add_argument("requirement")
    ap.add_argument("--source", default="")
    ap.add_argument("--alias", action="append", default=[])
    ap.add_argument("--program", choices=sorted(PROGRAMS))
    ap.add_argument("--model", default="opus-5-5")
    ap.add_argument("--effort", default="medium")
    ap.add_argument("--element", action="append", help="a stored element; repeat for each")
    ap.add_argument("--dry-run", action="store_true", help="build the requests, send nothing")
    ap.add_argument("--fake-look-in", action="append",
                    help="dry run: pretend the first answer asked to look in this policy")
    search_pg.add_args(ap, reed=True)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    reed = None
    if not a.dry_run:
        from llm import Reed
        reed = Reed(a.model, a.effort)
    s = search_pg.open_searcher(a)
    search_pg.use_reed_store(a, s)
    out = Judge(s, reed).run(a.requirement, a.source, a.alias, a.program,
                                        fake_look_in=a.fake_look_in, elements=a.element)
    if a.dry_run:
        for i, u in enumerate(out.pop("requests"), 1):
            print(f"=== REQUEST {i} ({len(u) // 4} tokens approx.) ===\n{u}\n")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
