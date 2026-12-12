"""Builds data/eval/review.html: every test item with the expected verdict, each model's
answer (parts, quotes, explanation) and the full text of every clause it was shown,
with quoted passages highlighted. Your own verdicts and notes are kept in the browser
(localStorage) and can be exported as JSON.

    python readily/review_page.py        # free: reads saved results only
"""
import json, re
from pathlib import Path

EVAL = Path("data/eval")
MODELS = {"sonnet-5-5": "Sonnet 5.5", "opus-5-5": "Opus 5.5"}


def quote_spans(text, quote):
    words = re.findall(r"\w+", quote)
    if not words:
        return None
    pat = r"\W+".join(re.escape(w) for w in words)
    m = re.search(pat, text, re.I)
    return [m.start(), m.end()] if m else None


def main():
    labels = {x["id"]: x for x in json.load(open(EVAL / "verdict_labels.json", encoding="utf-8"))["labels"]}
    chunks = {}
    for line in open("data/policies/chunks.jsonl", encoding="utf-8"):
        c = json.loads(line)
        chunks[c["id"]] = c
    titles = {}
    for line in open("data/policies/policies.jsonl", encoding="utf-8"):
        p = json.loads(line)
        titles[p["policy"]] = p.get("title", "")

    results = {m: {r["id"]: r for r in json.load(open(EVAL / f"verdict_results.{m}.json", encoding="utf-8"))}
               for m in MODELS}
    order = [r["id"] for r in json.load(open(EVAL / f"verdict_results.{next(iter(MODELS))}.json", encoding="utf-8"))]

    items = []
    for iid in order:
        lab = labels[iid]
        any_r = results[next(iter(MODELS))][iid]
        clause_meta = {}
        answers = {}
        for m, name in MODELS.items():
            r = results[m][iid]
            for c in r["clauses"]:
                meta = clause_meta.setdefault(c["id"], {"how": c["how"], "via": c["via"], "shown_to": []})
                meta["shown_to"].append(name)
            answers[name] = {k: r[k] for k in ("got", "model_verdict", "mark", "rounds", "looked_in",
                                                "explanation", "elements", "cost_usd")}
        clauses = []
        for cid, meta in clause_meta.items():
            c = chunks.get(cid, {})
            text = c.get("text", "(clause text not found)")
            marks = []
            for name, a in answers.items():
                for e in a["elements"]:
                    if e["status"] in ("met", "conflict") and e.get("clause_id") == cid:
                        sp = quote_spans(text, e["quote"])
                        if sp:
                            marks.append(sp + [name])
            pol = cid.split(":")[0]
            clauses.append({"id": cid, "title": titles.get(pol, ""), "pages": c.get("pages"),
                            "text": text, "marks": marks, **meta})
        items.append({"id": iid, "group": "Hospice (questionnaire)" if iid.startswith("H") else "ECM Guide",
                      "requirement": any_r["requirement"], "source": any_r["source"],
                      "expected": lab["expected"], "acceptable": lab["acceptable"], "reason": lab["reason"],
                      "kind": lab["kind"], "answers": answers, "clauses": clauses})

    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", data)
    out = EVAL / "review.html"
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(items)} items)")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Verdict review: 33 test items</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1b;--mute:#6b6b66;--line:#e3e2dd;
 --covered:#2f7d4f;--partial:#b7791f;--conflict:#b83232;--not_covered:#5a5a5a;--accent:#2b59c3}
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:12px 24px}
h1{font-size:18px;margin:0 0 4px}
.sub{color:var(--mute);font-size:13px}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;align-items:center}
.bar button{border:1px solid var(--line);background:var(--card);border-radius:16px;padding:4px 12px;cursor:pointer;font:inherit;font-size:13px}
.bar button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.bar .sp{flex:1}
main{max-width:1100px;margin:0 auto;padding:16px 24px 80px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:14px 0}
.top{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}
.iid{font-weight:700;font-size:16px}
.src{color:var(--mute);font-size:12.5px}
.req{margin:8px 0 12px;font-size:15px}
.verdicts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.v{border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:13px}
.v .who{color:var(--mute);font-size:12px}
.chip{display:inline-block;border-radius:4px;padding:1px 8px;color:#fff;font-weight:600;font-size:12.5px;margin-top:3px}
.chip.covered{background:var(--covered)}.chip.partial{background:var(--partial)}
.chip.conflict{background:var(--conflict)}.chip.not_covered{background:var(--not_covered)}
.mark{font-size:11.5px;margin-left:6px;color:var(--mute)}
.mark.WRONG{color:var(--conflict);font-weight:700}
.v select,.v textarea{width:100%;font:inherit;font-size:13px;margin-top:4px;border:1px solid var(--line);border-radius:6px;padding:4px}
.v textarea{min-height:46px;resize:vertical}
details{margin-top:10px;border-top:1px solid var(--line);padding-top:8px}
summary{cursor:pointer;font-weight:600;font-size:13.5px}
.reason{font-size:13.5px;color:var(--ink);margin:6px 0 0}
.expl{font-size:13.5px;margin:8px 0}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px}
td,th{border-top:1px solid var(--line);padding:6px 6px;vertical-align:top;text-align:left}
th{font-size:12px;color:var(--mute);font-weight:600}
.st{font-weight:700;white-space:nowrap}
.st.met{color:var(--covered)}.st.conflict{color:var(--conflict)}.st.not_met{color:var(--mute)}
.q{font-style:italic}
.cl{border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:8px 0;font-size:13px}
.cl .h{display:flex;gap:8px;flex-wrap:wrap;align-items:baseline}
.cl .cid{font-weight:700}
.tag{font-size:11.5px;border-radius:4px;padding:0 6px;background:#eef1f8;color:var(--accent)}
.tag.look{background:#fdf0e1;color:#8a5a12}
.cl pre{white-space:pre-wrap;font:inherit;margin:6px 0 0}
mark{background:#fff0a8;padding:0 1px}
mark.both{background:#c9f0d2}
.empty{color:var(--mute);text-align:center;padding:40px}
@media (max-width:800px){.verdicts{grid-template-columns:1fr 1fr}}
</style></head>
<body>
<header>
 <h1>Verdict review: 33 test items</h1>
 <div class="sub">Each card has the requirement, my expected verdict, both models' answers and every clause they were shown. Highlighted text is what a model quoted (green when both quoted it). Your verdicts and notes save in this browser.</div>
 <div class="bar" id="bar">
  <button data-f="all" class="on">All</button>
  <button data-f="wrong">A model is WRONG</button>
  <button data-f="disagree">Models disagree</button>
  <button data-f="H">Hospice</button>
  <button data-f="A">ECM</button>
  <button data-f="todo">Not reviewed by me</button>
  <span class="sp"></span>
  <span class="sub" id="count"></span>
  <button id="export">Export my verdicts</button>
 </div>
</header>
<main id="list"></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const ITEMS = JSON.parse(document.getElementById('data').textContent);
const KEY = 'readily-verdict-review';
const mine = JSON.parse(localStorage.getItem(KEY) || '{}');
const save = () => localStorage.setItem(KEY, JSON.stringify(mine));
const VERDICTS = ['covered','partial','conflict','not_covered'];
const el = (tag, attrs={}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs)) {
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v);
  }
  for (const k of kids) if (k != null) e.append(k);
  return e;
};
const chip = v => el('span', {class:'chip '+v, text:v.replace('_',' ')});

function highlighted(text, marks) {
  const pre = el('pre');
  if (!marks.length) { pre.textContent = text; return pre; }
  // merge spans; a span quoted by both models is green
  const owners = new Array(text.length).fill(null).map(() => new Set());
  for (const [s,e,who] of marks) for (let i=s;i<e;i++) owners[i].add(who);
  let i = 0;
  while (i < text.length) {
    const n = owners[i].size; let j = i;
    while (j < text.length && owners[j].size === n) j++;
    const seg = text.slice(i, j);
    if (n === 0) pre.append(seg);
    else { const m = el('mark', {class: n > 1 ? 'both' : '', title: 'quoted by ' + [...owners[i]].join(' and '), text: seg}); pre.append(m); }
    i = j;
  }
  return pre;
}

function card(it) {
  const c = el('div', {class:'card', id: it.id});
  c.append(el('div', {class:'top'}, el('span',{class:'iid',text:it.id}), el('span',{class:'src',text:it.source}),
    it.kind === 'gap' ? el('span',{class:'tag',text:'expected gap'}) : null));
  c.append(el('div', {class:'req', text: it.requirement}));

  const grid = el('div', {class:'verdicts'});
  const exp = el('div', {class:'v'}, el('div',{class:'who',text:'Expected (my label)'}), chip(it.expected));
  if (it.acceptable.length) exp.append(el('div',{class:'who',text:'also acceptable: ' + it.acceptable.join(', ').replaceAll('_',' ')}));
  grid.append(exp);
  for (const [name, a] of Object.entries(it.answers)) {
    const v = el('div', {class:'v'}, el('div',{class:'who',text:name}), chip(a.got), el('span',{class:'mark '+a.mark,text:a.mark}));
    if (a.model_verdict !== a.got) v.append(el('div',{class:'who',text:'model said ' + a.model_verdict.replace('_',' ') + '; recomputed from its parts'}));
    if (a.looked_in.length) v.append(el('div',{class:'who',text:'second look in ' + a.looked_in.join(', ')}));
    grid.append(v);
  }
  const m = mine[it.id] || {};
  const sel = el('select');
  sel.append(el('option', {value:'', text:'-- my verdict --'}));
  for (const v of VERDICTS) { const o = el('option',{value:v,text:v.replace('_',' ')}); if (m.verdict === v) o.selected = true; sel.append(o); }
  const note = el('textarea', {placeholder:'my note'}); note.value = m.note || '';
  const upd = () => { mine[it.id] = {verdict: sel.value, note: note.value}; save(); refreshCount(); };
  sel.onchange = upd; note.oninput = upd;
  grid.append(el('div', {class:'v'}, el('div',{class:'who',text:'Me'}), sel, note));
  c.append(grid);

  const why = el('details', {}, el('summary',{text:'Why I labelled it ' + it.expected.replace('_',' ')}), el('p',{class:'reason',text:it.reason}));
  c.append(why);

  for (const [name, a] of Object.entries(it.answers)) {
    const d = el('details', {}, el('summary', {text: name + ': explanation and parts (' + a.elements.length + ')'}));
    d.append(el('p', {class:'expl', text: a.explanation}));
    const t = el('table'); t.append(el('tr',{}, el('th',{text:'Status'}), el('th',{text:'Part of the requirement'}), el('th',{text:'Clause and quote'}), el('th',{text:'Model note'})));
    for (const e of a.elements) {
      const q = el('td'); if (e.clause_id) q.append(el('div',{text:e.clause_id + (e.cited_as ? ' (cited as ' + e.cited_as + ')' : '')}));
      if (e.quote) q.append(el('div',{class:'q',text:'"' + e.quote + '"'}));
      if (e.quote_verified === false) q.append(el('div',{class:'st conflict',text:'quote not found in clause'}));
      t.append(el('tr',{}, el('td',{class:'st '+e.status,text:e.status.replace('_',' ')+(e.general?' (general clause)':'')}), el('td',{text:e.element}), q, el('td',{text:e.note})));
    }
    d.append(t); c.append(d);
  }

  const dc = el('details', {}, el('summary', {text: 'Clauses shown (' + it.clauses.length + ')'}));
  for (const cl of it.clauses) {
    const h = el('div', {class:'h'}, el('span',{class:'cid',text:cl.id}), el('span',{class:'src',text:cl.title + (cl.pages ? '  p.' + (cl.pages[0] === cl.pages[1] ? cl.pages[0] : cl.pages.join('-')) : '')}));
    if (cl.how === 'neighbour') h.append(el('span',{class:'tag',text:'neighbour of ' + cl.via}));
    if (cl.how === 'look_in') h.append(el('span',{class:'tag look',text:'second look in ' + cl.via}));
    if (cl.shown_to.length < 2) h.append(el('span',{class:'tag look',text:'shown to ' + cl.shown_to[0] + ' only'}));
    dc.append(el('div', {class:'cl'}, h, highlighted(cl.text, cl.marks)));
  }
  c.append(dc);
  return c;
}

let filter = 'all';
function show() {
  const list = document.getElementById('list'); list.innerHTML = '';
  const keep = ITEMS.filter(it => {
    const a = Object.values(it.answers);
    if (filter === 'wrong') return a.some(x => x.mark === 'WRONG');
    if (filter === 'disagree') return new Set(a.map(x => x.got)).size > 1;
    if (filter === 'H' || filter === 'A') return it.id.startsWith(filter);
    if (filter === 'todo') return !(mine[it.id] && mine[it.id].verdict);
    return true;
  });
  keep.forEach(it => list.append(card(it)));
  if (!keep.length) list.append(el('div',{class:'empty',text:'Nothing here.'}));
  refreshCount(keep.length);
}
function refreshCount(n) {
  const done = ITEMS.filter(it => mine[it.id] && mine[it.id].verdict).length;
  document.getElementById('count').textContent = (n != null ? n + ' shown · ' : '') + done + '/' + ITEMS.length + ' reviewed by me';
}
document.getElementById('bar').addEventListener('click', e => {
  const f = e.target.dataset && e.target.dataset.f; if (!f) return;
  filter = f; document.querySelectorAll('#bar button[data-f]').forEach(b => b.classList.toggle('on', b.dataset.f === f)); show();
});
document.getElementById('export').onclick = () => {
  const out = ITEMS.map(it => ({id: it.id, expected: it.expected,
    sonnet: it.answers['Sonnet 5.5'].got, opus: it.answers['Opus 5.5'].got,
    mine: (mine[it.id]||{}).verdict || null, note: (mine[it.id]||{}).note || ''}));
  const a = el('a', {href: URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type:'application/json'})), download: 'my_verdicts.json'});
  document.body.append(a); a.click(); a.remove();
};
show();
</script>
</body></html>
"""

if __name__ == "__main__":
    main()
