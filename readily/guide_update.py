"""The Guide-update workflow behind the app's "Guide updates" tab.

A Guide (a DHCS policy guide PDF) moves through four steps:

  1. choose parts   updated markers only / full sweep / sections Alex ticks  (guide_parts.py)
  2. extract rules  one Reed call per part, every sentence accounted for  (extract_rules.py)
  3. check rules    each rule searched in the P&Ps and judged             (verdict.py, as run_ecm.py)
  4. gaps           grouped by tier, conflicts first; Alex accepts or changes each verdict

Everything a Guide has is kept in its own folder, data/app/guides/<id>/:

  meta.json       title, program, the parts currently selected, how they were chosen
  structure.json  the parsed Guide (guide_structure.py)
  parts.json      every part ever extracted, by key (a key stays the same for the same text)
  rules.json      every rule, with tier and review flags; Alex's edits are kept on the rule
  rulings.json    per part: sentences ruled out (heading, background...) and any unresolved
  checks.json     per rule: the verdict, quotes, clauses read and the rule text it judged
  decisions.json  per rule: Alex's accept / change, with her note

and data/app/journal.jsonl records every decision and rule edit, for the Profile tab.

On Postgres (DATABASE_URL set) the same records are rows and columns of the main database instead
(answers_db: guides, guide_parts, guide_rules, answer_parts ...) and the journal is the main
journal; _read and _write below send a Guide's or a questionnaire's record there, so the code of
the two tabs is the same either way. The PDFs stay in the folders.

The January 2026 ECM Guide is filled from the earlier command-line run (data/ecm/) the first
time the app starts, so its rules and checks are not paid for twice.
"""
from __future__ import annotations

import contextlib, csv, hashlib, io, json, os, re, shutil, threading, time
from collections import Counter
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))

from gaps import tier, ORDER  # noqa: E402
import answers_db  # noqa: E402
import guide_parts  # noqa: E402
import word_doc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("READILY_DATA", ROOT / "data" / "app"))
GUIDES = DATA / "guides"
JOURNAL = DATA / "journal.jsonl"
DEFAULT_ID = "ecm-2026-01"
EXTRACT_MODEL, EXTRACT_EFFORT = "sonnet-5-5", "high"
CHECK_MODEL, CHECK_EFFORT = "sonnet-5-5", "medium"
VERDICTS = ("covered", "partial", "not_covered", "conflict")
TIER_NAMES = {"gap": "Mandatory", "recommended": "Recommended", "context": "Context"}
GROUP_OF = {"gap": "gaps", "recommended": "recommended_not_adopted", "context": "context_not_reflected"}
RULES_PER_1000_WORDS = 14.8          # the January 2026 extraction: 132 rules from 8,917 words
MANDATORY_SHARE = 70 / 132

LOCK = threading.RLock()             # one writer at a time for every file below


# ---------------------------------------------------------------- storage
def on_db() -> bool:
    """Whether Guides and questionnaires are kept in the main database (policies_app.database)."""
    import policies_app as pa
    return pa.database()


def _record(path: Path) -> tuple[str, str, str] | None:
    """On Postgres, a Guide's or questionnaire's record (guides/<id>/rules.json) as (kind, id, name)."""
    p = Path(path)
    kind = {"questionnaires": "questionnaire", "guides": "guide"}.get(p.parent.parent.name)
    if kind and p.suffix == ".json" and p.stem in answers_db.NAMES[kind] and on_db():
        return kind, p.parent.name, p.stem
    return None


def _read(path: Path, default):
    r = _record(path)
    if r:
        import policies_app as pa
        return answers_db.load(pa.store("main"), *r, default)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _write(path: Path, data) -> None:
    r = _record(path)
    if r:
        import policies_app as pa
        with pa._own("main") as c:
            answers_db.save(c, *r, data, pa.ANALYST)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _write_all(folder: Path, records: dict) -> None:
    """Several records of one Guide or questionnaire, meta first; on Postgres in one transaction."""
    if on_db():
        import policies_app as pa
        with pa._own("main") as c, c.transaction():
            for name, data in records.items():
                answers_db.save(c, *_record(folder / f"{name}.json"), data, pa.ANALYST)
        return
    for name, data in records.items():
        _write(folder / f"{name}.json", data)


def _exists(folder: Path) -> bool:
    """Whether a Guide or questionnaire with this folder exists (its meta record)."""
    r = _record(folder / "meta.json")
    if r:
        import policies_app as pa
        return answers_db.exists(pa.store("main"), r[0], r[1])
    return (folder / "meta.json").exists()


def _ids(top: Path) -> list[str]:
    """The Guides (top = GUIDES) or questionnaires there are, by id."""
    kind = {"questionnaires": "questionnaire", "guides": "guide"}[top.name]
    if on_db():
        import policies_app as pa
        return answers_db.codes(pa.store("main"), kind)
    return sorted(f.parent.name for f in top.glob("*/meta.json"))


def deciding(entry: dict):
    """Around the write of Alex's decision. On Postgres the database journals the change itself
    (with the row as it was) and this names it and adds entry's details; on files, a no-op and
    the caller journals the entry."""
    if not on_db():
        return contextlib.nullcontext()
    import policies_app as pa
    return answers_db.acting(pa.ANALYST, entry["action"],
                             {k: v for k, v in entry.items()
                              if k not in ("t", "tab", "item", "action", "questionnaire", "guide")})


def gdir(gid: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]{1,60}", gid or ""):
        raise KeyError(gid)
    d = GUIDES / gid
    if not _exists(d):
        raise KeyError(gid)
    return d


def meta(gid: str) -> dict:
    return _read(gdir(gid) / "meta.json", {})


def journal(entry: dict) -> dict:
    entry = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), **entry}
    if on_db():
        import policies_app as pa
        with pa._own("main") as c:
            answers_db.journal(c, entry, pa.ANALYST)
        return entry
    with LOCK:
        JOURNAL.parent.mkdir(parents=True, exist_ok=True)
        with JOURNAL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_journal() -> list[dict]:
    if on_db():
        import policies_app as pa
        return answers_db.read_journal(pa.store("main"), pa.ANALYST)
    if not JOURNAL.exists():
        return []
    return [json.loads(line) for line in JOURNAL.read_text(encoding="utf-8").splitlines() if line.strip()]


def rule_hash(rule: dict) -> str:
    """What the check judged. A check whose hash differs from the rule's is out of date."""
    keep = {k: rule.get(k) for k in ("question", "elements", "aliases", "strength", "obligation")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:12]


def _part_sig(part: dict) -> str:
    return hashlib.sha256("|".join(s["id"] for s in part["sentences"]).encode()).hexdigest()[:12]


# ---------------------------------------------------------------- guides
def list_guides() -> list[dict]:
    seed_default()
    out = []
    for gid in _ids(GUIDES):
        m = _read(GUIDES / gid / "meta.json", {})
        out.append({k: m.get(k) for k in ("id", "title", "program", "added", "status", "markers")})
    out.sort(key=lambda m: (m["id"] != DEFAULT_ID, m.get("added") or ""))
    return out


def markers_of(structure: dict) -> list[dict]:
    """The "(Updated ...)" labels in a Guide and how many parts each opens."""
    c = Counter(n.get("updated") for n in structure["nodes"]
                if n.get("updated_marker") and n["type"] != "footnote" and n.get("updated"))
    out = []
    for label, _ in sorted(c.items(), key=lambda kv: _marker_date(kv[0]), reverse=True):
        out.append({"label": label, "parts": len(guide_parts.by_markers(structure, label))})
    return out


def _marker_date(label: str) -> tuple:
    months = "january february march april may june july august september october november december".split()
    m = re.search(r"(\w+)\s+(\d{4})", label or "")
    if not m:
        return (0, 0)
    mo = months.index(m.group(1).lower()) + 1 if m.group(1).lower() in months else 0
    return (int(m.group(2)), mo)


def add_guide(pdf_bytes: bytes, title: str, program: str, progress=lambda **k: None) -> str:
    """Save an uploaded Guide and parse it (free, a few seconds a page on a small server)."""
    from guide_structure import GuideParser
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "guide"
    gid, k = base, 2
    while (GUIDES / gid).exists() or _exists(GUIDES / gid):
        gid, k = f"{base}-{k}", k + 1
    d = GUIDES / gid
    d.mkdir(parents=True)
    (d / "guide.pdf").write_bytes(pdf_bytes)
    m = {"id": gid, "title": title, "program": program or "", "added": time.strftime("%Y-%m-%d %H:%M"),
         "status": "parsing", "selection": [], "chosen": None}
    _write(d / "meta.json", m)
    try:
        progress(message="Reading the Guide's headings, paragraphs, tables and footnotes (2–3 minutes for a 150-page Guide)")
        structure = GuideParser(str(d / "guide.pdf")).parse().to_json()
        _write(d / "structure.json", structure)
        m.update(status="ready", markers=markers_of(structure),
                 pages=max((p for n in structure["nodes"] for p in n["pages"]), default=0),
                 sentences=sum(len(n["sentences"]) for n in structure["nodes"]))
    except Exception as e:  # keep the folder so the failure can be looked at
        m.update(status="failed", error=f"{type(e).__name__}: {e}")
    _write(d / "meta.json", m)
    return gid


def seed_default() -> None:
    """Fill the January 2026 ECM Guide from the earlier command-line run, once."""
    d = GUIDES / DEFAULT_ID
    if on_db() or (d / "meta.json").exists():     # on Postgres the import brought it (db_import)
        return
    ecm = ROOT / "data" / "ecm"
    if not (ecm / "guide_structure.json").exists():
        return
    with LOCK:
        d.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ecm / "guide_structure.json", d / "structure.json")
        structure = _read(d / "structure.json", {})
        parts = {}
        for u in _read(ecm / "unit_registers.json", []):
            parts[u["id"]] = {"key": u["id"], "id": u["id"], "title": u["title"], "pages": u["pages"],
                              "words": u["words"], "marker": "Updated January 2026",
                              "sentences": u["sentences"], "sig": None}
        for p in parts.values():
            p["sig"] = _part_sig(p)
        rulings = {}
        for f in sorted((ecm / "rules").glob("*.json")):
            x = _read(f, {})
            rulings[x["part"]] = {"rulings": x["rulings"], "unresolved": x["unresolved"]}
        rules = _read(ecm / "requirements_jan2026.json", [])
        checks = {}
        for c in _read(ecm / "checks.sonnet-5-5.json", []):
            r = next((x for x in rules if x["id"] == c["id"]), None)
            if r:
                checks[c["id"]] = {**c, "rule_hash": rule_hash(r), "model": "sonnet-5-5"}
        _write(d / "parts.json", parts)
        _write(d / "rules.json", rules)
        _write(d / "rulings.json", rulings)
        _write(d / "checks.json", checks)
        _write(d / "decisions.json", {})
        _write(d / "meta.json", {
            "id": DEFAULT_ID, "title": "DHCS ECM Policy Guide (January 2026)", "program": "ECM",
            "added": time.strftime("%Y-%m-%d %H:%M"), "status": "ready", "markers": markers_of(structure),
            "pages": max((p for n in structure["nodes"] for p in n["pages"]), default=0),
            "sentences": sum(len(n["sentences"]) for n in structure["nodes"]),
            "selection": list(parts), "chosen": {"mode": "markers", "marker": "Updated January 2026",
                                                  "note": "first run: parts mapped by hand"}})


def structure_of(gid: str) -> dict:
    return _read(gdir(gid) / "structure.json", {"nodes": [], "footnotes": {}})


def sentences_of(gid: str) -> dict[str, dict]:
    """Every sentence, table row and footnote of the Guide by id: {text, page, heading}."""
    out = {}
    g = structure_of(gid)
    for n in g["nodes"] + list(g["footnotes"].values()):
        head = " > ".join(n.get("heading_path") or [])
        for s in n.get("sentences") or []:
            out[s["id"]] = {"text": s["text"], "page": s.get("page"), "heading": head}
    for p in _read(gdir(gid) / "parts.json", {}).values():
        for s in p["sentences"]:
            out.setdefault(s["id"], {"text": s["text"], "page": s.get("page"), "heading": s.get("heading", "")})
    return out


# ---------------------------------------------------------------- step 1: choose parts
def outline(gid: str) -> dict:
    g = structure_of(gid)
    return {"outline": guide_parts.outline(g), "markers": meta(gid).get("markers") or markers_of(g)}


def plan(gid: str, mode: str, marker: str | None = None, sections: list[str] | None = None) -> dict:
    """The parts a choice gives, which are already extracted (free), and what the rest costs."""
    from extract_rules import estimate
    g = structure_of(gid)
    if mode == "markers":
        parts = guide_parts.by_markers(g, marker or None)
    elif mode == "full":
        parts = guide_parts.by_sections(g, None)
    elif mode == "sections":
        if not sections:
            return {"parts": [], "new_parts": 0, "words": 0, "new_words": 0, "extract_usd": [0, 0],
                    "rules_expected": 0, "check_usd": [0, 0]}
        parts = guide_parts.by_sections(g, sections)
    else:
        raise ValueError(f"unknown mode {mode}")
    stored = _read(gdir(gid) / "parts.json", {})
    by_sig = {p["sig"]: k for k, p in stored.items()}
    rows, new = [], []
    for p in parts:
        sig = _part_sig(p)
        done = by_sig.get(sig)
        rows.append({"id": p["id"], "title": p["title"], "pages": p["pages"], "words": p["words"],
                     "marker": p.get("marker"), "done": bool(done), "key": done})
        if not done:
            new.append(p)
    _, _, est = estimate(new, EXTRACT_MODEL) if new else (0, 0, [(0, 0, 0.0), (0, 0, 0.0)])
    new_words = sum(p["words"] for p in new)
    rules_expected = round(new_words / 1000 * RULES_PER_1000_WORDS)
    per_rule = check_cost_per_rule()
    return {"parts": rows, "new_parts": len(new), "words": sum(p["words"] for p in parts),
            "new_words": new_words, "model": EXTRACT_MODEL,
            "extract_usd": [round(est[0][2], 2), round(est[1][2], 2)],
            "rules_expected": rules_expected,
            "check_usd": [round(rules_expected * MANDATORY_SHARE * per_rule, 2), round(rules_expected * per_rule, 2)]}


def check_cost_per_rule(model: str = CHECK_MODEL) -> float:
    from llm import PRICES
    from run_ecm import TOKENS_IN, TOKENS_OUT
    p = PRICES[model]
    return (TOKENS_IN * p["in"] + TOKENS_OUT * p["out"]) / 1e6


# ---------------------------------------------------------------- step 2: extract rules
def extract(gid: str, mode: str, marker: str | None, sections: list[str] | None, progress) -> dict:
    """Extract rules for every chosen part not already extracted; make the choice the selection."""
    from extract_rules import extract_part
    from llm import Reed
    from rule_checks import fidelity
    d = gdir(gid)
    g = structure_of(gid)
    parts = (guide_parts.by_markers(g, marker or None) if mode == "markers"
             else guide_parts.by_sections(g, None if mode == "full" else sections))
    reed = Reed(EXTRACT_MODEL, EXTRACT_EFFORT)
    with LOCK:
        stored = _read(d / "parts.json", {})
    by_sig = {p["sig"]: k for k, p in stored.items()}
    selection, todo = [], []
    for p in parts:
        sig = _part_sig(p)
        if sig in by_sig:
            selection.append(by_sig[sig])
            continue
        key, n = p["id"], 2
        while key in stored or key in {t[0] for t in todo}:
            key, n = f"{p['id']}~{n}", n + 1
        todo.append((key, {**p, "key": key, "sig": sig}))
        selection.append(key)
    progress(total=len(todo), done=0, message=f"{len(parts) - len(todo)} parts already extracted")
    for k, (key, p) in enumerate(todo, 1):
        progress(message=f"Extracting rules from {p['title']} (pages {p['pages'][0]}-{p['pages'][-1]})")
        res = extract_part(reed, {**p, "id": key}, step=f"extract.{gid}.{key}", origin="app")
        with LOCK:
            stored = _read(d / "parts.json", {})
            stored[key] = {k2: p[k2] for k2 in ("key", "id", "title", "pages", "words", "marker", "sentences", "sig")}
            _write(d / "parts.json", stored)
            sent = sentences_of(gid)
            text = {i: s["text"] for i, s in sent.items()}
            rules = [r for r in _read(d / "rules.json", []) if r["part"] != key]
            for r in res["rules"]:
                r["tier"] = tier(r["strength"])
                r["review_flags"] = fidelity(r, text)
            _write(d / "rules.json", rules + res["rules"])
            rulings = _read(d / "rulings.json", {})
            rulings[key] = {"rulings": res["rulings"], "unresolved": res["unresolved"]}
            _write(d / "rulings.json", rulings)
        progress(done=k, spent=round(reed.spent, 4))
    with LOCK:
        m = meta(gid)
        m["selection"] = selection
        m["chosen"] = {"mode": mode, "marker": marker, "sections": sections or []}
        _write(d / "meta.json", m)
    return {"parts": len(selection), "extracted": len(todo), "spent": round(reed.spent, 4)}


def rules_view(gid: str) -> dict:
    d = gdir(gid)
    m = meta(gid)
    parts = _read(d / "parts.json", {})
    rules = _read(d / "rules.json", [])
    rulings = _read(d / "rulings.json", {})
    checks = _read(d / "checks.json", {})
    sent = sentences_of(gid)
    out = []
    for key in m.get("selection") or []:
        p = parts.get(key)
        if not p:
            continue
        rs = []
        for r in rules:
            if r["part"] != key:
                continue
            c = checks.get(r["id"])
            rs.append({**r, "tier": r.get("tier") or tier(r.get("strength", "must")),
                       "source_text": [{"id": i, **sent.get(i, {"text": "(sentence not found)", "page": None})}
                                       for i in r.get("sources", [])],
                       "checked": bool(c), "stale": bool(c) and c.get("rule_hash") != rule_hash(r)})
        rl = rulings.get(key, {})
        out.append({"key": key, "title": p["title"], "pages": p["pages"], "words": p["words"],
                    "marker": p.get("marker"), "rules": rs,
                    "rulings": [{**x, **sent.get(x["id"], {})} for x in rl.get("rulings", [])],
                    "unresolved": rl.get("unresolved", [])})
    return {"guide": m, "parts": out}


def _page_span(pages: list) -> str:
    if not pages:
        return ""
    return f"page {pages[0]}" if pages[0] == pages[-1] else f"pages {pages[0]}-{pages[-1]}"


def _nn(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def rules_docx(gid: str) -> bytes:
    """Every rule of the selected parts as a Word document: the rule, the Guide's own words and
    their page. Reed's checks are left out on purpose, so Alex can check the P&Ps by hand."""
    v = rules_view(gid)
    n = sum(len(p["rules"]) for p in v["parts"])
    tiers = Counter(r["tier"] for p in v["parts"] for r in p["rules"])
    doc = [("title", f"{v['guide']['title']}: requirements"),
           ("subtitle", f"{_nn(n, 'rule')} from {_nn(len(v['parts']), 'part')} of the Guide "
                        f"({', '.join(f'{tiers[t]} {TIER_NAMES[t].lower()}' for t in TIER_NAMES if tiers[t])}). "
                        f"Exported {time.strftime('%d %B %Y')}."),
           ("note", "Each rule is written as a question the P&P should answer, followed by the Guide "
                    "sentences it comes from and their page. These are the requirements only: they have "
                    "not been checked against the P&Ps.")]
    for p in v["parts"]:
        doc.append(("h1", p["title"]))
        doc.append(("note", " · ".join(x for x in (_page_span(p["pages"]), p.get("marker") or "",
                                                     _nn(len(p["rules"]), "rule")) if x)))
        for r in p["rules"]:
            tags = [TIER_NAMES[r["tier"]], r.get("strength") or ""]
            if r.get("origin") == "added by Alex":
                tags.append("added by Alex")
            elif r.get("edited"):
                tags.append(f"edited {r['edited']}")
            doc.append(("h2", f"{r['id']} · {' · '.join(t for t in tags if t)}"))
            doc.append(("p", [("Rule: ", "b"), (r["question"], "")]))
            if r.get("review_flags"):
                doc.append(("note", "Check this rule: " + "; ".join(r["review_flags"])
                            + " (not found in its Guide sentences)"))
            for s in r["source_text"]:
                where = f"p. {s['page']}" if s.get("page") else "page unknown"
                doc.append(("quote", [(f"{where}  ", "b"), (f"“{s['text']}”", "")]))
            if not r["source_text"]:
                doc.append(("note", "No Guide sentence is linked to this rule."))
    return word_doc.docx_bytes(doc)


RULE_FIELDS =("question", "obligation", "elements", "aliases", "strength", "scope")


def edit_rule(gid: str, rule_id: str, fields: dict) -> dict:
    from rule_checks import fidelity
    d = gdir(gid)
    with LOCK:
        rules = _read(d / "rules.json", [])
        r = next((x for x in rules if x["id"] == rule_id), None)
        if r is None:
            raise KeyError(rule_id)
        before = {k: r.get(k) for k in RULE_FIELDS}
        for k in RULE_FIELDS:
            if k in fields:
                r[k] = fields[k]
        if not r.get("elements"):
            r["elements"] = [r.get("obligation") or r.get("question")]
        r["tier"] = tier(r["strength"])
        r["review_flags"] = fidelity(r, {i: s["text"] for i, s in sentences_of(gid).items()})
        r["edited"] = time.strftime("%Y-%m-%d %H:%M")
        _write(d / "rules.json", rules)
    changed = {k: {"from": before[k], "to": r.get(k)} for k in RULE_FIELDS if before[k] != r.get(k)}
    journal({"tab": "guide", "guide": gid, "item": rule_id, "action": "edit rule",
             "question": r["question"], "changed": changed})
    return r


def add_rule(gid: str, part: str, fields: dict) -> dict:
    d = gdir(gid)
    with LOCK:
        rules = _read(d / "rules.json", [])
        n = 1 + sum(1 for r in rules if r["part"] == part and r["id"].startswith(f"{part}.n"))
        r = {"id": f"{part}.n{n}", "part": part, "origin": "added by Alex", "actor": "MCP", "type": "pp_requirement",
             "strength": "must", "question": "", "obligation": "", "elements": [], "aliases": [], "scope": "",
             "dates": [], "sources": fields.pop("sources", []) or []}
        rules.append(r)
        _write(d / "rules.json", rules)
    out = edit_rule(gid, r["id"], fields)
    journal({"tab": "guide", "guide": gid, "item": r["id"], "action": "add rule", "question": out["question"]})
    return out


def delete_rule(gid: str, rule_id: str) -> None:
    d = gdir(gid)
    with LOCK:
        rules = _read(d / "rules.json", [])
        r = next((x for x in rules if x["id"] == rule_id), None)
        if r is None:
            raise KeyError(rule_id)
        _write(d / "rules.json", [x for x in rules if x["id"] != rule_id])
    journal({"tab": "guide", "guide": gid, "item": rule_id, "action": "delete rule", "question": r["question"]})


# ---------------------------------------------------------------- step 3: check rules
def to_check(gid: str, tiers: list[str]) -> dict:
    d = gdir(gid)
    sel = set(meta(gid).get("selection") or [])
    checks = _read(d / "checks.json", {})
    log = _policy_log()
    rows = {"new": [], "stale": [], "done": []}
    for r in _read(d / "rules.json", []):
        if r["part"] not in sel or (r.get("tier") or tier(r.get("strength", "must"))) not in tiers:
            continue
        c = checks.get(r["id"])
        fresh = c and c.get("rule_hash") == rule_hash(r) and not policy_changed(c, c.get("checked_at"), log)
        rows["done" if fresh else ("stale" if c else "new")].append(r["id"])
    n = len(rows["new"]) + len(rows["stale"])
    per = check_cost_per_rule()
    counts = Counter((r.get("tier") or tier(r.get("strength", "must"))) for r in _read(d / "rules.json", [])
                     if r["part"] in sel)
    return {"new": len(rows["new"]), "stale": len(rows["stale"]), "done": len(rows["done"]),
            "usd": round(n * per, 2), "model": CHECK_MODEL, "ids": rows["new"] + rows["stale"],
            "tier_counts": {t: counts.get(t, 0) for t in TIER_NAMES}}


def _judge(model: str, effort: str):
    """Sonnet with the policy library the app keeps (policies_app: Alex can add P&Ps)."""
    import policies_app as pa
    from llm import Reed
    from verdict import Judge
    return Judge(pa.searcher(), Reed(model, effort), defs=pa.definitions())


def _policy_log() -> list[dict]:
    import policies_app as pa
    return pa.changes()


def policy_changed(rec: dict, when: str | None, log: list[dict]) -> list[dict]:
    import policies_app as pa
    return pa.changed_since(rec, when, log)


def source_line(gid: str, rule: dict, parts: dict) -> str:
    p = parts.get(rule["part"], {})
    pages = p.get("pages") or []
    pg = f", pages {pages[0]}-{pages[-1]}" if len(pages) > 1 and pages[0] != pages[-1] else \
        (f", page {pages[0]}" if pages else "")
    mk = f" ({p['marker']})" if p.get("marker") else ""
    return f"{meta(gid)['title']}, {p.get('title', rule['part'])}{mk}{pg}"


def check(gid: str, tiers: list[str], progress) -> dict:
    d = gdir(gid)
    ids = to_check(gid, tiers)["ids"]
    progress(total=len(ids), done=0, message="Loading the policy search (first time takes a minute)")
    judge = _judge(CHECK_MODEL, CHECK_EFFORT)
    program = meta(gid).get("program") or None
    spent = 0.0
    for k, rid in enumerate(ids, 1):
        with LOCK:
            rules = {r["id"]: r for r in _read(d / "rules.json", [])}
            parts = _read(d / "parts.json", {})
        rule = rules.get(rid)
        if rule is None:
            continue
        progress(message=f"Checking {rid}: {rule['question'][:110]}")
        res = judge.run(rule["question"], source_line(gid, rule, parts), aliases=rule.get("aliases") or (),
                        program=program if program in ("ECM",) else None, step=f"ecm.{rid}",
                        elements=rule.get("elements") or [rule["obligation"]])
        spent += res.get("cost_usd") or 0
        with LOCK:
            checks = _read(d / "checks.json", {})
            checks[rid] = {**{f: rule.get(f) for f in ("id", "part", "strength", "type", "actor", "obligation",
                                                       "question", "sources", "review_flags")},
                           "tier": tier(rule.get("strength", "must")), "guide": source_line(gid, rule, parts),
                           **res, "rule_hash": rule_hash(rule), "model": CHECK_MODEL,
                           "checked_at": time.strftime("%Y-%m-%d %H:%M:%S")}
            _write(d / "checks.json", checks)
        progress(done=k, spent=round(spent, 4))
    return {"checked": len(ids), "spent": round(spent, 4)}


# ---------------------------------------------------------------- step 4: gaps
_HOME = re.compile(r"natural place[^.]*?\b((?:[A-Z]{2}\.\d{3,4}[A-Z]?)(?:[^.]*?(?:[A-Z]{2}\.\d{3,4}[A-Z]?))*)")
_PID = re.compile(r"\b[A-Z]{2}\.\d{3,4}[A-Z]?\b")


def suggested_home(check: dict) -> list[str]:
    m = _HOME.search(check.get("explanation") or "")
    if m:
        return list(dict.fromkeys(_PID.findall(m.group(1))))
    pols = Counter(c["policy"] for c in check.get("citations") or [])
    return [p for p, _ in pols.most_common(1)]


def results(gid: str) -> dict:
    d = gdir(gid)
    sel = set(meta(gid).get("selection") or [])
    rules = {r["id"]: r for r in _read(d / "rules.json", []) if r["part"] in sel}
    checks = _read(d / "checks.json", {})
    decisions = _read(d / "decisions.json", {})
    parts = _read(d / "parts.json", {})
    sent = sentences_of(gid)
    log = _policy_log()
    rows = []
    for rid, r in rules.items():
        c = checks.get(rid)
        if not c:
            continue
        dec = decisions.get(rid)
        final = (dec or {}).get("verdict") or c["verdict"]
        t = r.get("tier") or tier(r.get("strength", "must"))
        group = "covered" if final == "covered" else GROUP_OF[t]
        p = parts.get(r["part"], {})
        rows.append({
            "id": rid, "part": r["part"], "part_title": p.get("title"), "pages": p.get("pages"),
            "tier": t, "strength": r.get("strength"), "question": r["question"], "obligation": r.get("obligation"),
            "guide": c.get("guide"), "group": group, "model_verdict": c["verdict"], "verdict": final,
            "decision": dec, "stale": c.get("rule_hash") != rule_hash(r),
            "policy_changed": policy_changed(c, c.get("checked_at"), log),
            "explanation": c.get("explanation"), "elements": c.get("elements") or [],
            "citations": c.get("citations") or [], "general_only": c.get("general_only") or [],
            "home": suggested_home(c), "review_flags": r.get("review_flags") or [],
            "source_text": [{"id": i, **sent.get(i, {"text": "", "page": None})} for i in r.get("sources", [])],
            "checked_at": c.get("checked_at"), "words_read": c.get("words_read"),
        })
    gorder = {"gaps": 0, "recommended_not_adopted": 1, "context_not_reflected": 2, "covered": 3}
    rows.sort(key=lambda x: (gorder[x["group"]], ORDER.get(x["verdict"], 9), x["part"], x["id"]))
    unchecked = [rid for rid in rules if rid not in checks]
    counts = Counter(x["group"] for x in rows)
    return {"guide": meta(gid), "rows": rows, "counts": {g: counts.get(g, 0) for g in gorder},
            "reviewed": sum(1 for x in rows if x["decision"]), "unchecked": len(unchecked)}


def decide(gid: str, rule_id: str, action: str, verdict: str | None, note: str) -> dict:
    d = gdir(gid)
    with LOCK:
        checks = _read(d / "checks.json", {})
        c = checks.get(rule_id)
        if c is None:
            raise KeyError(rule_id)
        if action == "accept":
            verdict = c["verdict"]
        elif action == "change":
            if verdict not in VERDICTS:
                raise ValueError(f"verdict must be one of {VERDICTS}")
        elif action == "undo":
            decisions = _read(d / "decisions.json", {})
            old = decisions.pop(rule_id, None)
            entry = {"tab": "guide", "guide": gid, "item": rule_id, "action": "undo",
                     "question": c["question"], "from": (old or {}).get("verdict")}
            with deciding(entry):
                _write(d / "decisions.json", decisions)
            if not on_db():
                journal(entry)
            return {}
        else:
            raise ValueError(action)
        decisions = _read(d / "decisions.json", {})
        dec = {"action": action, "verdict": verdict, "model_verdict": c["verdict"], "note": note or "",
               "t": time.strftime("%Y-%m-%d %H:%M")}
        decisions[rule_id] = dec
        entry = {"tab": "guide", "guide": gid, "item": rule_id, "action": action, "question": c["question"],
                 "model_verdict": c["verdict"], "verdict": verdict, "note": note or ""}
        with deciding(entry):
            _write(d / "decisions.json", decisions)
    if not on_db():
        journal(entry)
    return dec


def results_csv(gid: str) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["rule", "group", "tier", "strength", "verdict", "Reed's verdict", "Alex", "note", "requirement",
                "Guide source", "explanation", "suggested home", "quotes (clause: text)"])
    for r in results(gid)["rows"]:
        dec = r["decision"] or {}
        quotes = " | ".join(f"{e['clause_id']}: {e['quote']}" for e in r["elements"] if e.get("quote"))
        w.writerow([r["id"], r["group"], TIER_NAMES[r["tier"]], r["strength"], r["verdict"], r["model_verdict"],
                    dec.get("action", ""), dec.get("note", ""), r["question"], r["guide"], r["explanation"],
                    ", ".join(r["home"]), quotes])
    return buf.getvalue()
