"""Map the ECM Policy Guide's "(Updated January 2026)" parts: page range, text, word count.

Each unit runs from its marked heading to the next heading at the same or a higher level
(boundaries checked by hand against the Guide's bold headings). Writes data/ecm/updated_units.json.
"""
import json, re, sys
from pathlib import Path
import pymupdf

GUIDE = Path(__file__).resolve().parents[2] / "ECM Policy Guidelines.pdf"
OUT = Path(__file__).resolve().parents[1] / "data" / "ecm" / "updated_units.json"

# id, title, (start page, start text), (end page, end text: excluded), likely ECM P&P, note
UNITS = [
    ("IV.0", "Section IV overview: ECM Populations of Focus", (10, "ECM POPULATIONS OF FOCUS"), (11, "Detailed Population of Focus"), "GG.1354", "overview graphic"),
    ("IV.1.A", "POF 1 Homelessness: eligibility criteria", (11, "Population of Focus Eligibility Criteria"), (15, "Examples of Eligible MCP Members"), "GG.1354", "new definition from Jan 2026 plus the older definition"),
    ("IV.1.B", "POF 1 Homelessness: examples of eligible Members", (15, "Examples of Eligible MCP Members"), (15, "Operational Guidance"), "GG.1354", ""),
    ("IV.1.C.oe", "POF 1 Homelessness: outreach and engagement", (16, "Outreach and Engagement:"), (16, "Comprehensive Assessment and Care Management Plan:"), "GG.1354", ""),
    ("IV.1.C.svc", "POF 1 Homelessness: examples of applicable ECM services", (17, "Examples of Applicable ECM Services"), (17, "(Updated January 2026) Community Supports"), "GG.1353", ""),
    ("IV.1.C.cs", "POF 1 Homelessness: Community Supports", (17, "(Updated January 2026) Community Supports"), (18, "Provider Contracting:"), "GG.1353", ""),
    ("IV.1.C.pc", "POF 1 Homelessness: provider contracting", (18, "Provider Contracting:"), (19, "2. Individuals At Risk"), "GG.1356", ""),
    ("IV.3.C.pc", "POF 3 Mental health/SUD: provider contracting", (30, "Provider Contracting:"), (31, "4. Individuals Transitioning"), "GG.1356", ""),
    ("IV.4.B", "POF 4 Transitioning from incarceration: examples", (33, "Examples of Eligible MCP Members"), (33, "Operational Guidance"), "GG.1354", ""),
    ("IV.7.B", "POF 7 CCS/WCM children: examples", (42, "Examples of Eligible MCP Members"), (43, "Operational Guidance"), "GG.1354", ""),
    ("IV.8.B", "POF 8 Child welfare: examples", (47, "Examples of Eligible MCP Members"), (47, "Operational Guidance"), "GG.1354", ""),
    ("IV.9.C.id", "POF 9 Birth equity: identification", (51, "Identification:"), (52, "Outreach and Engagement:"), "GG.1354", ""),
    ("IV.9.C.pc", "POF 9 Birth equity: provider contracting", (54, "Provider Contracting:"), (55, "CORE SERVICE COMPONENTS"), "GG.1356", ""),
    ("VI.fig2", "Figure 2: approaches to ECM overlaps / non-duplication", (63, "Figure 2"), (65, "1915(c) Waiver Programs"), "GG.1353", "table"),
    ("VI.wic", "CDPH WIC program overlap", (88, "Women, Infant"), (89, "ECM Provider Network"), "GG.1353", ""),
    ("VII.network", "Development of a diverse ECM provider network", (89, "Development of a Diverse ECM"), (93, "ECM Provider Directory"), "GG.1356", "priority provider tables"),
    ("VII.docsys", "Requirement to have a care management documentation system", (97, "Requirement to have a Care"), (97, "ECM Provider Payment"), "GG.1356", ""),
    ("VIII.referrals", "ECM referrals for Members", (99, "ECM Referrals for Members"), (101, "MCP Identification of Members"), "GG.1354", ""),
    ("VIII.auth", "Authorizing ECM, incl. standard authorization timeframes", (102, "Authorizing ECM for MCP Members"), (104, "ECM Streamlined Authorization"), "GG.1354", ""),
    ("VIII.streamlined", "ECM streamlined authorization requirements", (104, "ECM Streamlined Authorization"), (110, "Prime & Subcontractor"), "GG.1354", "Figure 5 table"),
]


def norm(s):
    return re.sub(r"\s+", " ", s.replace("’", "'")).strip()


def page_text(doc, p):
    return norm(doc[p - 1].get_text())


def extract(doc, start, end):
    (sp, st), (ep, et) = start, end
    parts = []
    for p in range(sp, ep + 1):
        t = page_text(doc, p)
        a = t.find(st) if p == sp else 0
        b = t.find(et, a + len(st) if p == sp else 0) if p == ep else len(t)
        if a < 0 or b < 0:
            raise ValueError(f"marker not found on p{p}: {st if a < 0 else et!r}")
        parts.append((p, t[a:b]))
    return parts


def main():
    doc = pymupdf.open(GUIDE)
    out = []
    for uid, title, start, end, pp, note in UNITS:
        parts = extract(doc, start, end)
        text = "\n".join(f"[p{p}] {t}" for p, t in parts)
        out.append(dict(id=uid, title=title, pages=[start[0], end[0] if parts[-1][1] else end[0] - 1],
                        words=sum(len(t.split()) for _, t in parts), likely_policy=pp, note=note, text=text))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for u in out:
        print(f"{u['id']:17} p{u['pages'][0]}-{u['pages'][1]:<4} {u['words']:5} words  {u['likely_policy']}  {u['title']}")
    print("total words:", sum(u["words"] for u in out))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
