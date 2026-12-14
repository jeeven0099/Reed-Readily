"""Which defined terms a clause uses, and where each is defined.

A clause's own P&P wins: if GG.1503 defines "Hospice Care", that definition is
used. A term the P&P does not define itself falls back to the Medi-Cal Glossary
of Terms (AA.1000), which CalOptima's P&Ps rely on for their capitalised terms.

Used in two places:
  * verdict_prompt.Definitions  - the definitions Reed reads with the clauses;
  * build_index (--defs)        - definitions appended to each clause's search
                                  text, so meaning and keyword search see them.

How a term is recognised in a clause (case as written: P&Ps capitalise defined terms):
  * the term itself, plural allowed       "Member" / "Members"
  * the term without its acronym          "Enhanced Care Management"
  * the acronym in place of the long name "ECM Provider" for
                                          "Enhanced Care Management (ECM) Provider"
  * the bare acronym, only for the term the acronym names: "DHCS" matches
    "Department of Health Care Services (DHCS)", not the five other glossary
    terms that start with it. When several terms end in the same acronym
    ("Primary Care Provider (PCP)", "Primary Care Practitioner/Physician (PCP)"),
    the bare acronym brings in only the shortest (the P&P's own on a tie).
"""
import json, re
from pathlib import Path

GLOSSARY = "AA.1000"
ACRONYM = re.compile(r"\(([A-Z][A-Za-z0-9&/-]{1,11})\)")


def _read_jsonl(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _ids(v) -> list[str]:
    if not v:
        return []
    return json.loads(v.replace("'", '"')) if isinstance(v, str) else list(v)


def _is_acronym(a: str) -> bool:
    return sum(ch.isupper() for ch in a) >= 2   # "ECM", "HIPAA"; not "(Pharmacy)"


class _Entry:
    """One definition, with the forms that recognise it in text."""
    __slots__ = ("did", "term", "definition", "policy", "pages", "forms", "acronym", "base",
                 "rx", "rx_i", "_acr_rx")

    def __init__(self, d: dict, policy: str):
        self.did, self.term, self.definition, self.policy = d["id"], d["term"], d["definition"], policy
        uses = d.get("used_by") or []
        use = next((u for u in uses if u["policy"] == policy), None)
        if use is None and uses:   # a glossary wording merged under another P&P's entry: cite where it is recorded
            use = uses[0]
            self.policy = use["policy"]
        self.pages = [use["page_start"], use["page_end"]] if use else [0, 0]
        t = self.term.strip()
        acrs = [a for a in ACRONYM.findall(t) if _is_acronym(a)]
        # "(ECM)" and "(Global)" can be left out; a qualifier like "(Pharmacy)" cannot:
        # "Assignment (Pharmacy)" must not match every "Assignment".
        droppable = set(acrs) | {"Global"}
        short = re.sub(r"\s*\(([^)]*)\)", lambda m: "" if m.group(1) in droppable else m.group(0), t)
        short = re.sub(r"\s+", " ", short).strip()
        self.base = re.sub(r"\s*\([^)]*\)", "", t).strip().lower()
        forms = [t, short]
        for a in acrs:
            m = re.search(rf"([A-Z][\w’'/-]*(?:\s+(?:of|and|for|the|&|[A-Z][\w’'/-]*))*)\s*\({re.escape(a)}\)", t)
            if m:
                forms.append(re.sub(r"\s+", " ", t[:m.start()] + a + t[m.end():]).strip())
        # the bare acronym only if the term ends with it: it names this term, not a longer one
        self.acronym = acrs[-1] if acrs and t.endswith(f"({acrs[-1]})") else None
        self.forms = [f for f in dict.fromkeys(forms) if len(f) > 1 and f != self.acronym]
        alt = "|".join(re.escape(f) for f in sorted(self.forms, key=len, reverse=True))
        self.rx = re.compile(rf"(?<![\w-])(?:{alt})(?:s|es)?(?![\w-])") if alt else None
        self.rx_i = re.compile(self.rx.pattern, re.I) if self.rx else None
        self._acr_rx = re.compile(rf"(?<![\w-]){re.escape(self.acronym)}s?(?![\w-])") if self.acronym else None

    def spans(self, text: str, loose=False) -> tuple[str | None, list[tuple[int, int]]]:
        """('term' | 'acronym' | None, where it occurs). loose: case ignored for
        terms of two words or more (a requirement may write "hospice care");
        one-word terms always match as written, so "state" is not "State"."""
        if self.rx is not None:
            rx = self.rx_i if loose and " " in self.base else self.rx
            low = text.lower() if rx is self.rx_i else text
            if any((f.lower() if rx is self.rx_i else f) in low for f in self.forms):
                found = [m.span() for m in rx.finditer(text)]
                if found:
                    return "term", found
        if self._acr_rx is not None and self.acronym in text:
            found = [m.span() for m in self._acr_rx.finditer(text)]
            if found:
                return "acronym", found
        return None, []


class DefinedTerms:
    def __init__(self, data_dir="data/policies", definitions=None, policies=None):
        """From the library's files (data_dir), or from rows already loaded: definitions (the
        merged glossary, as definitions.jsonl holds it) and policies (as policies.jsonl), which
        is how the main database's library (library_db.load) is read."""
        if definitions is None or policies is None:
            data = Path(data_dir)
            definitions = _read_jsonl(data / "definitions.jsonl")
            policies = _read_jsonl(data / "policies.jsonl")
        self.by_id = {d["id"]: d for d in definitions}
        self.policies = {p["policy"]: p for p in policies}
        self._own: dict[str, list[_Entry]] = {}
        self.glossary = self._entries(GLOSSARY)

    def _entries(self, pol: str) -> list[_Entry]:
        if pol not in self._own:
            p = self.policies.get(pol) or {}
            self._own[pol] = [_Entry(self.by_id[i], pol) for i in _ids(p.get("defines")) if i in self.by_id]
        return self._own[pol]

    def candidates(self, pol: str) -> list[_Entry]:
        """The policy's own definitions, then glossary terms it does not define itself
        ("Member (Global)" is skipped when the P&P defines "Member")."""
        own = self._entries(pol) if pol != GLOSSARY else []
        have = {e.base for e in own}
        return own + [g for g in self.glossary if g.base not in have]

    def _scan(self, cands: list[_Entry], text: str, loose=False) -> dict:
        """{entry: 'term'|'acronym'} for the candidates the text uses. Longer terms
        are looked for first and their words blanked out, so "Network" inside
        "Health Network" is not a use of "Network"."""
        out, buf = {}, list(text)
        for e in sorted(cands, key=lambda e: -max((len(f) for f in e.forms), default=0)):
            how, found = e.spans("".join(buf), loose)
            if how:
                out[e] = how
            if how == "term":   # a bare acronym is shared: find() picks its owner
                for a, b in found:
                    buf[a:b] = "\x00" * (b - a)
        return out

    def find(self, pol: str, text: str, also: str = "") -> list[dict]:
        """Defined terms the text uses (case as written), plus any the `also` text
        names (for the requirement; see _Entry.spans). Own P&P first, then glossary,
        each in definition order. A bare acronym brings in one term: own P&P
        or glossary: the shortest term ending in it. Each: term, definition, policy (where it is
        defined), pages, source ('own'/'glossary'), in_also, def_id."""
        cands = self.candidates(pol)
        own_ids = self._own_ids(pol)
        in_text = self._scan(cands, text)
        in_also = self._scan(cands, also, loose=True) if also else {}
        hits, by_acr, bases = [], {}, set()
        for e in cands:
            if e.base in bases:
                continue
            how, req = in_text.get(e), e in in_also
            if how == "term" or req:
                hits.append((e, req)); bases.add(e.base)
            elif how == "acronym":
                best = by_acr.get(e.acronym)
                # the term the acronym stands for is the shortest one ending in it
                # ("Department of Health Care Services (DHCS)", not "Contract with
                # the ... (DHCS)"); the P&P's own wording wins a tie
                rank = (len(e.base), e.did not in own_ids)
                if best is None or rank < (len(best.base), best.did not in own_ids):
                    by_acr[e.acronym] = e
        named = {e.acronym for e, _ in hits if e.acronym}
        for a, e in by_acr.items():
            if a not in named and e.base not in bases:
                hits.append((e, False)); bases.add(e.base)
        return [{"term": e.term, "definition": e.definition, "policy": e.policy, "pages": e.pages,
                 "source": "own" if e.did in own_ids else "glossary",
                 "in_also": req, "def_id": e.did} for e, req in hits]

    def _own_ids(self, pol: str) -> set:
        if pol == GLOSSARY:
            return set()
        if not hasattr(self, "_own_id_cache"):
            self._own_id_cache = {}
        if pol not in self._own_id_cache:
            self._own_id_cache[pol] = {e.did for e in self._entries(pol)}
        return self._own_id_cache[pol]
