"""Free code checks on extracted rules: does each rule report the Guide's numbers faithfully?

The extraction check (extract_rules.problems) only proves that no Guide sentence was skipped.
It cannot see a rule that says "5 calendar days" where the Guide says "five (5) working days".
This check takes every number in a rule (with the unit that follows it: hours, working days,
months, percent ...) and every month name, and requires the same number and unit to appear in
the Guide sentences the rule cites. Written numbers count as digits ("five (5)" = "5").

A failure does not prove the rule wrong; it marks the rule for review before it is checked
against the P&Ps.

    python readily/rule_checks.py data/ecm/requirements_jan2026.json
"""
from __future__ import annotations

import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "data/ecm/guide_structure.json"
REG = ROOT / "data/ecm/unit_registers.json"

WORDS = {w: str(k) for k, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
WORDS.update({"thirty": "30", "forty": "40", "forty-five": "45", "sixty": "60", "ninety": "90",
              "hundred": "100", "first": "1", "second": "2", "third": "3"})
MONTHS = ("january february march april may june july august september october november "
          "december").split()
# Units that change the meaning of a number. Longest first so "working days" wins over "days".
UNITS = ["calendar days", "working days", "business days", "calendar day", "working day",
         "business day", "days", "day", "hours", "hour", "weeks", "week", "months", "month",
         "years", "year", "percent", "%", "visits", "members", "miles", "minutes"]
_UNIT_RE = "|".join(re.escape(u) for u in UNITS)
_NUM_RE = re.compile(rf"\b(\d+(?:[.,]\d+)*)(?:\s*(?:-|to)\s*\d+)?\s*(?:-\s*)?({_UNIT_RE})?(?![a-z])")
_ORDINAL_WORDS = {"first", "second", "third"}


def norm(text: str) -> str:
    """Lowercase; written numbers to digits; drop the "(5)" after "five"; singular units."""
    t = text.lower().replace("’", "'").replace("–", "-").replace("—", "-").replace(" ", " ")
    # footnote markers glued to words ("Plan6") would read as numbers
    t = re.sub(r"\b([a-z]{2,})\d{1,3}\b", r"\1", t)
    t = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r"\1", t)

    def word(m):
        w = m.group(0)
        return w if w in _ORDINAL_WORDS else WORDS[w]   # "first" stays a word: too ambiguous
    t = re.sub(r"\b(" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")\b", word, t)
    t = re.sub(r"\b(\d+)\s*\(\s*\1\s*\)", r"\1", t)          # "5 (5)" -> "5"
    t = re.sub(r"(\d),(\d{3})\b", r"\1\2", t)                # 1,000 -> 1000
    t = re.sub(r"\bpercent\b", "%", t)
    return re.sub(r"\s+", " ", t)


def _unit(u: str | None) -> str | None:
    if not u:
        return None
    u = u.rstrip("s") if u not in ("%",) else u
    return {"business day": "working day"}.get(u, u)


def facts(text: str) -> set[tuple]:
    """("num", "5", "working day") / ("num", "2025", None) / ("month", "january")."""
    t = norm(text)
    out = set()
    for m in _NUM_RE.finditer(t):
        out.add(("num", m.group(1).replace(",", ""), _unit(m.group(2))))
    for mo in MONTHS:
        if mo == "may":   # "may" is nearly always the verb
            if re.search(r"\bmay \d{1,2}\b|\bmay,? \d{4}\b", t):
                out.add(("month", "may"))
        elif re.search(rf"\b{mo}\b", t):
            out.add(("month", mo))
    return out


def sentence_text() -> dict[str, str]:
    """Every Guide sentence, table row and footnote, by id."""
    out = {}
    g = json.loads(GUIDE.read_text(encoding="utf-8"))
    for n in g["nodes"] + list(g["footnotes"].values()):
        for s in n.get("sentences") or []:
            out[s["id"]] = s["text"]
    if REG.exists():
        for u in json.loads(REG.read_text(encoding="utf-8")):
            for s in u["sentences"]:
                out.setdefault(s["id"], s["text"])
    return out


def rule_text(rule: dict) -> str:
    dates = [d["value"] if isinstance(d, dict) else d for d in rule.get("dates") or []]
    return "\n".join([rule.get("obligation", ""), rule.get("question", ""), rule.get("scope", ""),
                      *rule.get("elements", []), *dates])


def fidelity(rule: dict, sentences: dict[str, str]) -> list[str]:
    """Numbers, units and months in the rule that its cited sentences do not contain."""
    missing_ids = [i for i in rule.get("sources", []) if i not in sentences]
    src = facts("\n".join(sentences.get(i, "") for i in rule.get("sources", [])))
    src_nums = {f[1] for f in src if f[0] == "num"}
    out = [f"cites unknown sentence {i}" for i in missing_ids]
    for f in sorted(facts(rule_text(rule)), key=str):
        if f in src:
            continue
        if f[0] == "month":
            out.append(f"month '{f[1]}' is not in the cited sentences")
        elif f[2] is None and f[1] in src_nums:
            continue                       # bare number present with some unit: fine
        elif f[2] is None:
            out.append(f"number {f[1]} is not in the cited sentences")
        elif f[1] in src_nums:
            units = sorted({u or "no unit" for k, n, *rest in src if k == "num" and n == f[1]
                            for u in rest})
            out.append(f"'{f[1]} {f[2]}' but the Guide has {f[1]} with: {', '.join(units)}")
        else:
            out.append(f"'{f[1]} {f[2]}' is not in the cited sentences")
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/ecm/requirements_jan2026.json"
    rules = json.loads(path.read_text(encoding="utf-8"))
    rules = rules["items"] if isinstance(rules, dict) else rules
    sentences = sentence_text()
    flagged = 0
    for k, r in enumerate(rules, 1):
        bad = fidelity(r, sentences)
        if bad:
            flagged += 1
            print(f"{r.get('id', f'#{k}')}: {r['obligation'][:110]}")
            for b in bad:
                print(f"    - {b}")
    print(f"\n{flagged} of {len(rules)} rules flagged for review")


if __name__ == "__main__":
    main()
