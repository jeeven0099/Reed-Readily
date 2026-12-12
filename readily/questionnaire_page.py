"""Builds data/questionnaire/review.html: every questionnaire question with its APL passage,
the parts it was split into, the model's verdict, explanation, each part's clause and quote,
and the full text of every clause the model was shown (quoted passages highlighted).
Your own verdicts and notes are kept in the browser (localStorage) and can be exported.

    python readily/questionnaire_page.py [--model sonnet-5-5]   # free: saved answers only
"""
import argparse, json, re
from pathlib import Path

QDIR = Path("data/questionnaire")


def quote_span(text, quote):
    words = re.findall(r"\w+", quote or "")
    if not words:
        return None
    m = re.search(r"\W+".join(re.escape(w) for w in words), text, re.I)
    return [m.start(), m.end()] if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet-5-5")
    ap.add_argument("--tag", default="", help="read answers.<model>.<tag>.json, write review.<tag>.html")
    a = ap.parse_args()
    suffix = f".{a.tag}" if a.tag else ""

    answers = json.load(open(QDIR / f"answers.{a.model}{suffix}.json", encoding="utf-8"))
    reasons = {x["id"]: x.get("reason", "") for x in
               json.load(open("data/eval/verdict_labels.json", encoding="utf-8"))["labels"]}
    chunks, titles = {}, {}
    for line in open("data/policies/chunks.jsonl", encoding="utf-8"):
        c = json.loads(line)
        chunks[c["id"]] = c
    for line in open("data/policies/policies.jsonl", encoding="utf-8"):
        p = json.loads(line)
        titles[p["policy"]] = p.get("title", "")

    items = []
    for r in sorted(answers, key=lambda r: r["n"]):
        clauses = []
        for c in r.get("clauses", []):
            ch = chunks.get(c["id"], {})
            text = c.get("text") or ch.get("text", "(clause text not found)")
            marks = [sp for e in r["elements"]
                     if e["status"] in ("met", "conflict") and e.get("clause_id") == c["id"]
                     for sp in [quote_span(text, e.get("quote"))] if sp]
            pages = c.get("pages") or ([ch.get("page_start"), ch.get("page_end")] if ch else None)
            clauses.append({"id": c["id"], "how": c.get("how"), "via": c.get("via"),
                            "title": titles.get(c["id"].split(":")[0], ""), "pages": pages,
                            "text": text, "marks": marks,
                            "cited": any(e.get("clause_id") == c["id"] for e in r["elements"])})
        lab = r.get("label") or None
        if lab:
            lab = {**lab, "reason": reasons.get(f"H{r['n']}", "")}
        items.append({"n": r["n"], "reference": r.get("reference", ""), "question": r["question"],
                      "apl": r.get("apl_passage"), "parts": r.get("parts") or [],
                      "verdict": r["verdict"], "model_verdict": r.get("model_verdict"),
                      "answer": r.get("answer"), "explanation": r.get("explanation", ""),
                      "elements": r["elements"], "rounds": r.get("rounds"),
                      "looked_in": r.get("looked_in") or [], "cost": r.get("cost_usd"),
                      "label": lab, "clauses": clauses})

    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    out = QDIR / f"review{suffix}.html"
    out.write_text(TEMPLATE.replace("__DATA__", data).replace("__MODEL__", a.model + suffix), encoding="utf-8")
    print(f"wrote {out} ({len(items)} questions)")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Questionnaire review: APL 25-008</title>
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
.bar button,.bar input{border:1px solid var(--line);background:var(--card);border-radius:16px;padding:4px 12px;font:inherit;font-size:13px}
.bar button{cursor:pointer}
.bar button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
.bar .sp{flex:1}
main{max-width:1100px;margin:0 auto;padding:16px 24px 80px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:14px 0}
.top{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.qn{font-weight:700;font-size:16px}
.src{color:var(--mute);font-size:12.5px}
.req{margin:8px 0 12px;font-size:15px}
.ans{font-weight:700;font-size:13px;border:1px solid var(--line);border-radius:4px;padding:0 8px}
.ans.Yes{color:var(--covered);border-color:var(--covered)}
.chip{display:inline-block;border-radius:4px;padding:1px 8px;color:#fff;font-weight:600;font-size:12.5px}
.chip.covered{background:var(--covered)}.chip.partial{background:var(--partial)}
.chip.conflict{background:var(--conflict)}.chip.not_covered{background:var(--not_covered)}
.mark{font-size:12px;color:var(--mute)}
.mark.WRONG{color:var(--conflict);font-weight:700}
.expl{font-size:14px;margin:6px 0 4px;background:#fafaf7;border-left:3px solid var(--line);padding:6px 10px}
.mine{display:flex;gap:8px;margin-top:8px}
.mine select,.mine textarea{font:inherit;font-size:13px;border:1px solid var(--line);border-radius:6px;padding:4px}
.mine textarea{flex:1;min-height:32px;resize:vertical}
details{margin-top:10px;border-top:1px solid var(--line);padding-top:8px}
summary{cursor:pointer;font-weight:600;font-size:13.5px}
.apl{font-size:13.5px;white-space:pre-wrap;margin:6px 0}
.apl ul{margin:4px 0 0 18px;padding:0}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px}
td,th{border-top:1px solid var(--line);padding:6px;vertical-align:top;text-align:left}
th{font-size:12px;color:var(--mute);font-weight:600}
.st{font-weight:700;white-space:nowrap}
.st.met{color:var(--covered)}.st.conflict{color:var(--conflict)}.st.not_met{color:var(--mute)}
.role{font-size:11.5px;color:var(--mute);white-space:nowrap}
.q{font-style:italic}
.cl{border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin:8px 0;font-size:13px}
.cl.cited{border-color:#9cc9ab}
.cl .h{display:flex;gap:8px;flex-wrap:wrap;align-items:baseline}
.cl .cid{font-weight:700}
.tag{font-size:11.5px;border-radius:4px;padding:0 6px;background:#eef1f8;color:var(--accent)}
.tag.look{background:#fdf0e1;color:#8a5a12}
.tag.used{background:#e3f4e8;color:var(--covered)}
.cl pre{white-space:pre-wrap;font:inherit;margin:6px 0 0}
mark{background:#fff0a8;padding:0 1px}
.empty{color:var(--mute);text-align:center;padding:40px}
</style></head>
<body>
<header>
 <h1>DHCS Regulatory Questionnaire (APL 25-008): model answers</h1>
 <div class="sub">Model: __MODEL__. Each card: the question, the APL passage it comes from, the parts it was split into, the verdict with each part's clause and quote, and every clause the model read (quoted text highlighted). Questions with an answer key show the expected verdict. Your verdicts and notes save in this browser.</div>
 <div class="bar" id="bar">
  <button data-f="all" class="on">All</button>
  <button data-f="covered">Yes (covered)</button>
  <button data-f="partial">Partial</button>
  <button data-f="conflict">Conflict</button>
  <button data-f="not_covered">Not covered</button>
  <button data-f="labelled">Has answer key</button>
  <button data-f="wrong">Answer key says WRONG</button>
  <button data-f="todo">Not reviewed by me</button>
  <input id="find" placeholder="Find text or Q number">
  <span class="sp"></span>
  <span class="sub" id="count"></span>
  <button id="export">Export my verdicts</button>
 </div>
</header>
<main id="list"></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const ITEMS = JSON.parse(document.getElementById('data').textContent);
const KEY = 'readily-questionnaire-review';
const mine = JSON.parse(localStorage.getItem(KEY) || '{}');
const save = () => localStorage.setItem(KEY, JSON.stringify(mine));
const VERDICTS = ['covered','partial','conflict','not_covered'];
const nice = v => (v || '').replaceAll('_',' ');
const el = (tag, attrs={}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs)) {
    if (k === 'class') e.className = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v);
  }
  for (const k of kids) if (k != null) e.append(k);
  return e;
};
const chip = v => el('span', {class:'chip '+v, text:nice(v)});

function highlighted(text, marks) {
  const pre = el('pre');
  const on = new Array(text.length).fill(false);
  for (const [s,e] of marks) for (let i=s;i<e;i++) on[i] = true;
  let i = 0;
  while (i < text.length) {
    let j = i; while (j < text.length && on[j] === on[i]) j++;
    const seg = text.slice(i, j);
    pre.append(on[i] ? el('mark', {text: seg}) : seg);
    i = j;
  }
  return pre;
}
const pageStr = p => !p || p[0] == null ? '' : ' p.' + (p[0] === p[1] ? p[0] : p.join('-'));
const roleStr = e => !e.role || e.role === 'demand' ? 'demand' : e.role + ' of ' + e.of;

function card(it) {
  const c = el('div', {class:'card', id: 'Q' + it.n});
  const top = el('div', {class:'top'}, el('span',{class:'qn',text:'Q' + it.n}),
    el('span',{class:'ans ' + it.answer, text: it.answer}), chip(it.verdict));
  if (it.model_verdict && it.model_verdict !== it.verdict)
    top.append(el('span',{class:'mark',text:'(model said ' + nice(it.model_verdict) + '; recomputed from its parts)'}));
  if (it.label) {
    top.append(el('span',{class:'mark',text:'answer key: ' + nice(it.label.expected) +
      (it.label.acceptable && it.label.acceptable.length ? ' (also ok: ' + it.label.acceptable.map(nice).join(', ') + ')' : '')}));
    top.append(el('span',{class:'mark ' + it.label.mark, text: it.label.mark}));
  }
  if (it.looked_in.length) top.append(el('span',{class:'tag look',text:'second look in ' + it.looked_in.join(', ')}));
  top.append(el('span',{class:'src',text:it.reference}));
  c.append(top);
  c.append(el('div', {class:'req', text: it.question}));
  c.append(el('div', {class:'expl', text: it.explanation}));

  const m = mine[it.n] || {};
  const sel = el('select');
  sel.append(el('option', {value:'', text:'-- my verdict --'}));
  for (const v of VERDICTS) { const o = el('option',{value:v,text:nice(v)}); if (m.verdict === v) o.selected = true; sel.append(o); }
  const note = el('textarea', {placeholder:'my note'}); note.value = m.note || '';
  const upd = () => { mine[it.n] = {verdict: sel.value, note: note.value}; save(); refreshCount(); };
  sel.onchange = upd; note.oninput = upd;
  c.append(el('div', {class:'mine'}, sel, note));

  const t = el('table');
  t.append(el('tr',{}, el('th',{text:'Status'}), el('th',{text:'Part'}), el('th',{text:'Role'}), el('th',{text:'Clause and quote'}), el('th',{text:'Model reasoning'})));
  it.elements.forEach((e, i) => {
    const q = el('td');
    if (e.clause_id) q.append(el('div',{text:e.clause_id + (e.general ? ' (general clause)' : '')}));
    if (e.quote) q.append(el('div',{class:'q',text:'"' + e.quote + '"'}));
    t.append(el('tr',{}, el('td',{class:'st '+e.status,text:nice(e.status)}),
      el('td',{text:(i+1) + '. ' + e.element}), el('td',{class:'role',text:roleStr(e)}), q, el('td',{text:e.note || ''})));
  });
  c.append(el('details', {open:''}, el('summary',{text:'Parts and reasoning (' + it.elements.length + ')'}), t));

  if (it.apl) {
    const d = el('details', {}, el('summary', {text:'APL passage: ' + (it.apl.heading || '') + ' (pages ' + (it.apl.pages || []).join('-') + ')'}));
    const box = el('div', {class:'apl', text: it.apl.passage || ''});
    if (it.apl.list && it.apl.list.length) { const ul = el('ul'); it.apl.list.forEach(x => ul.append(el('li',{text:x}))); box.append(ul); }
    d.append(box); c.append(d);
  }
  if (it.label && it.label.reason)
    c.append(el('details', {}, el('summary',{text:'Why the answer key says ' + nice(it.label.expected)}), el('p',{class:'apl',text:it.label.reason})));

  const dc = el('details', {}, el('summary', {text: 'Clauses the model read (' + it.clauses.length + ')'}));
  for (const cl of it.clauses) {
    const h = el('div', {class:'h'}, el('span',{class:'cid',text:cl.id}), el('span',{class:'src',text:cl.title + pageStr(cl.pages)}));
    if (cl.cited) h.append(el('span',{class:'tag used',text:'cited in a part'}));
    if (cl.how === 'neighbour') h.append(el('span',{class:'tag',text:'neighbour of ' + cl.via}));
    if (cl.how === 'look_in') h.append(el('span',{class:'tag look',text:'second look in ' + cl.via}));
    dc.append(el('div', {class:'cl' + (cl.cited ? ' cited' : '')}, h, highlighted(cl.text, cl.marks)));
  }
  c.append(dc);
  return c;
}

let filter = 'all', find = '';
function show() {
  const list = document.getElementById('list'); list.innerHTML = '';
  const f = find.trim().toLowerCase();
  const keep = ITEMS.filter(it => {
    if (f && !('q' + it.n === f || String(it.n) === f || it.question.toLowerCase().includes(f))) return false;
    if (VERDICTS.includes(filter)) return it.verdict === filter;
    if (filter === 'labelled') return !!it.label;
    if (filter === 'wrong') return it.label && it.label.mark === 'WRONG';
    if (filter === 'todo') return !(mine[it.n] && mine[it.n].verdict);
    return true;
  });
  keep.forEach(it => list.append(card(it)));
  if (!keep.length) list.append(el('div',{class:'empty',text:'Nothing here.'}));
  refreshCount(keep.length);
}
function refreshCount(n) {
  const done = ITEMS.filter(it => mine[it.n] && mine[it.n].verdict).length;
  const yes = ITEMS.filter(it => it.answer === 'Yes').length;
  document.getElementById('count').textContent = (n != null ? n + ' shown · ' : '') + 'Yes ' + yes + ' / No ' + (ITEMS.length - yes) + ' · ' + done + '/' + ITEMS.length + ' reviewed by me';
}
document.getElementById('bar').addEventListener('click', e => {
  const b = e.target.dataset && e.target.dataset.f; if (!b) return;
  filter = b; document.querySelectorAll('#bar button[data-f]').forEach(x => x.classList.toggle('on', x.dataset.f === b)); show();
});
document.getElementById('find').oninput = e => { find = e.target.value; show(); };
document.getElementById('export').onclick = () => {
  const out = ITEMS.map(it => ({q: it.n, model: it.verdict, answer_key: it.label ? it.label.expected : null,
    mine: (mine[it.n]||{}).verdict || null, note: (mine[it.n]||{}).note || ''}));
  const a = el('a', {href: URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type:'application/json'})), download: 'my_questionnaire_verdicts.json'});
  document.body.append(a); a.click(); a.remove();
};
show();
</script>
</body></html>
"""

if __name__ == "__main__":
    main()
