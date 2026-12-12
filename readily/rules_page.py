"""Builds data/ecm/rules.html: every January 2026 rule next to the Guide sentences it came from,
and, for each part, the sentences that became no rule with Reed's reason (heading, background...).

    python readily/rules_page.py        # free: reads saved files only
"""
import html, json
from collections import Counter
from pathlib import Path

ECM = Path("data/ecm")
COLOR = {"gap": "#b42318", "recommended": "#b54708", "context": "#475467"}
LABEL = {"gap": "mandatory", "recommended": "recommended", "context": "context"}


def esc(s):
    return html.escape(str(s or ""))


def main():
    rules = json.loads((ECM / "requirements_jan2026.json").read_text(encoding="utf-8"))
    units = json.loads((ECM / "unit_registers.json").read_text(encoding="utf-8"))
    sent = {s["id"]: s for u in units for s in u["sentences"]}
    by_part = {}
    for r in rules:
        by_part.setdefault(r["part"], []).append(r)
    tiers = Counter(r["tier"] for r in rules)

    out = [f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>ECM Guide January 2026 rules</title>
<style>
body{{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#101828}}
h2{{margin-top:40px;border-bottom:2px solid #eaecf0;padding-bottom:4px}}
.rule{{border:1px solid #eaecf0;border-radius:8px;padding:12px 14px;margin:12px 0}}
.tag{{display:inline-block;color:#fff;border-radius:4px;padding:0 6px;font-size:12px;margin-right:6px}}
.id{{font:12px monospace;color:#667085}}
.src{{background:#f9fafb;border-left:3px solid #d0d5dd;padding:6px 10px;margin-top:8px;font-size:14px}}
.src span{{font:11px monospace;color:#667085;margin-right:6px}}
.flag{{color:#b42318;font-size:13px}}
ul{{margin:4px 0}} details{{margin:8px 0;color:#475467}}
nav a{{margin-right:10px;font-size:13px}}
</style></head><body>
<h1>ECM Policy Guide: rules from the parts marked "Updated January 2026"</h1>
<p>{len(rules)} rules from {len(by_part) + sum(1 for u in units if u['id'] not in by_part)} parts:
{tiers['gap']} mandatory (must), {tiers['recommended']} recommended (should / may),
{tiers['context']} context (scope or exemption). Each rule shows the Guide sentences it was written from.</p>
<nav>""" + "".join(f'<a href="#{esc(u["id"])}">{esc(u["id"])} ({len(by_part.get(u["id"], []))})</a>'
                    for u in units) + "</nav>"]

    for u in units:
        rs = by_part.get(u["id"], [])
        pages = u["pages"]
        pg = f"pages {pages[0]}-{pages[-1]}" if len(pages) > 1 else f"page {pages[0]}"
        out.append(f'<h2 id="{esc(u["id"])}">{esc(u["id"])}: {esc(u["title"])} '
                   f'<small style="color:#667085">({pg}, {len(rs)} rules)</small></h2>')
        for r in rs:
            t = r["tier"]
            out.append(f'<div class="rule"><span class="tag" style="background:{COLOR[t]}">{LABEL[t]}</span>'
                       f'<span class="tag" style="background:#667085">{esc(r["strength"])}</span>'
                       f'<span class="id">{esc(r["id"])}</span>'
                       f'<div style="margin-top:6px"><b>{esc(r["obligation"])}</b></div>')
            if r.get("elements"):
                out.append("<ul>" + "".join(f"<li>{esc(e)}</li>" for e in r["elements"]) + "</ul>")
            for f in r.get("review_flags") or []:
                out.append(f'<div class="flag">check: {esc(f)}</div>')
            out.append('<div class="src">' + "<br>".join(
                f'<span>{esc(s)} p{esc(sent.get(s, {}).get("page", "?"))}</span>{esc(sent.get(s, {}).get("text", "(not found)"))}'
                for s in r.get("sources") or []) + "</div></div>")
        ruled = json.loads((ECM / "rules" / f"{u['id']}.json").read_text(encoding="utf-8")).get("rulings", []) \
            if (ECM / "rules" / f"{u['id']}.json").exists() else []
        if ruled:
            out.append(f"<details><summary>{len(ruled)} sentences that became no rule, and why</summary><ul>"
                       + "".join(f'<li><span class="id">{esc(x["id"])}</span> <i>{esc(x["ruling"])}</i>: '
                                 f'{esc(sent.get(x["id"], {}).get("text", ""))[:300]}<br>'
                                 f'<span style="font-size:13px">{esc(x["reason"])}</span></li>' for x in ruled)
                       + "</ul></details>")
    out.append("</body></html>")
    path = ECM / "rules.html"
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {path} ({len(rules)} rules)")


if __name__ == "__main__":
    main()
