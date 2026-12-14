"use strict";
// Readily front end: plain JS, no build. State lives here; every view is re-rendered from it.

const S = {
  gid: null, guides: [], step: "choose",
  outline: null, choice: { mode: "markers", marker: null, sections: new Set() }, plan: null,
  rules: null, ruleFilter: { tier: "all", q: "", flagged: false },
  checkTiers: new Set(["gap"]), checkEst: null,
  results: null, gapFilter: { group: "gaps", policy: "", review: "all", q: "", pchanged: false },
  editing: null, job: null,
};
const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => [...el.querySelectorAll(sel)];
const h = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const VNAME = { covered: "Covered", partial: "Partly covered", not_covered: "Not covered", conflict: "Conflict" };
const TNAME = { gap: "Mandatory", recommended: "Recommended", context: "Context" };
const GNAME = { gaps: "Mandatory gaps", recommended_not_adopted: "Recommendations not adopted", context_not_reflected: "Context not reflected", covered: "Covered" };
const pages = (p) => !p || !p.length ? "" : (p[0] === p[p.length - 1] ? `p. ${p[0]}` : `pp. ${p[0]}–${p[p.length - 1]}`);
const usd = (x) => `$${Number(x || 0).toFixed(2)}`;
const nn = (n, word, many) => `${n} ${n === 1 ? word : (many || word + "s")}`;
const polChanged = (list, what) => (list || []).length ? `<div class="note warn small">${list.map((c) => `<b>${h(c.policy)}</b> was ${c.action === "retired" ? "retired" : c.action === "added" ? "added" : "replaced"} on ${h(c.at)}`).join("; ")}, after this ${what}. ` : "";
const usdRange = (a) => a[0] === a[1] ? usd(a[0]) : `${usd(a[0])}–${usd(a[1])}`;

// ------------------------------------------------------------ Reed
// What Reed says in the side rail. Each tab keeps its latest line; a running job talks over it.
const REED = { tab: "questionnaire", lines: {}, busy: false, until: 0, last: "", tip: 0 };
const lowerFirst = (s) => (s ? s[0].toLowerCase() + s.slice(1) : s);
function reedSay(html, mood = "idle", pop = true) {
  const b = $("#reed-say");
  if (!b) return;
  if (REED.last !== html) {
    REED.last = html;
    b.innerHTML = html;
    if (pop) { b.classList.remove("pop"); void b.offsetWidth; b.classList.add("pop"); }
  }
  $("#reed").dataset.mood = mood;
  window.ReedFigure?.mood(mood);
}
function reedTab(tab, html, mood = "idle") {
  REED.lines[tab] = [html, mood];
  if (REED.tab === tab && !REED.busy && Date.now() > REED.until) reedSay(html, mood);
}
function reedBack() {
  if (REED.busy || Date.now() < REED.until) return;
  const l = REED.lines[REED.tab];
  if (l) reedSay(l[0], l[1]);
}
const TIPS = {
  questionnaire: ["I tick the clauses I cited, but the citations on the form are yours: tick or untick any clause I read.",
    "When every question is approved, I fill in the DHCS form with your answers and citations.",
    "<b>Open in full P&amp;P</b> on any clause shows it where it sits in the whole policy; <b>Back to questionnaire</b> brings you back to the same question.",
    "<b>Draft email</b> lists the requirements the P&amp;Ps don't cover yet, ready to paste into your email."],
  guide: ["Only want what changed? In step 1, choose the parts marked “Updated”.",
    "Every rule shows the Guide sentence it came from, so you can check how I read it.",
    "I show you the cost before any billed step, and I reuse work I've already done for free."],
  policies: ["Upload a revised P&amp;P and I'll show you the added, removed and reworded clauses before anything is saved.",
    "When a P&amp;P changes, I mark the answers and checks that read the old version, so you can re-run just those."],
  profile: ["Every approval, change and note is kept here with the time, as your audit trail."],
};
// Reed says something for a while, then goes back to the tab's usual line. A running job keeps the rail.
function reedHold(html, mood = "idle", ms = 9000) {
  if (REED.busy) return;
  REED.until = Date.now() + ms;
  reedSay(html, mood);
  setTimeout(reedBack, ms + 100);
}
function reedTip() {
  window.ReedFigure?.wave();
  const tips = TIPS[REED.tab] || [];
  if (tips.length) reedHold(tips[REED.tip++ % tips.length], "happy");
}

// What each filter shows, in Reed's words, said when Alex picks it.
const YES_NO = "A question is <b>Yes</b> only when it is Covered; Partly covered, Not covered and Conflict are all <b>No</b>.";
const FILTER_SAYS = {
  q: {
    all: "<b>All</b> shows every question in this questionnaire, answered or not, in order.",
    todo: "<b>To approve</b> shows the questions I've answered that you haven't decided on yet. Approve my answer or change the verdict, and the question moves to Approved.",
    done: "<b>Approved</b> shows the questions you've decided on: you approved my answer or changed the verdict. The filled form uses these decisions and the citations you ticked.",
    no: `<b>Answer No</b> shows the questions where the P&amp;Ps don't fully cover the requirement, by your verdict where you changed mine. ${YES_NO}`,
    yes: `<b>Answer Yes</b> shows the questions where the P&amp;Ps cover every part of the requirement, each part with a quoted clause. ${YES_NO}`,
    pchanged: "<b>P&amp;P changed</b> shows answers that read a P&amp;P that was replaced or retired after I answered. Answer them again to judge them on the current version.",
    covered: "<b>Covered</b> (Yes) shows the questions where every part of the requirement is met by a quoted P&amp;P clause.",
    partial: "<b>Partly covered</b> (No) shows the questions where some parts are met by a quoted clause, but at least one part is not found in the P&amp;Ps.",
    not_covered: "<b>Not covered</b> (No) shows the questions where no P&amp;P clause meets any part of the requirement.",
    conflict: "<b>Conflict</b> (No) shows the questions where a P&amp;P sets a different standard from the requirement, for example a longer deadline. These need a policy change, not just a mention.",
  },
  tier: {
    all: "<b>All</b> shows every rule I pulled from the parts you chose.",
    gap: "<b>Mandatory</b> shows the rules the plan must follow: <i>must</i>, <i>must not</i>, <i>expected</i>, and members' rights. A P&amp;P that misses one has a compliance gap.",
    recommended: "<b>Recommended</b> shows the <i>should</i> and <i>may</i> rules. A P&amp;P that leaves one out has not adopted a recommendation; it isn't out of compliance.",
    context: "<b>Context</b> shows the scope and exemption rules: limits or relief on the other rules. They are background for judging the rest.",
  },
  flagged: "Now showing only the rules where a number, unit or month in the rule isn't in its Guide sentences. Check those against the Guide text before I check them against the P&amp;Ps.",
  group: {
    gaps: "<b>Mandatory gaps</b> shows the mandatory rules the P&amp;Ps don't fully cover: Partly covered, Not covered or Conflict, by your verdict where you changed mine. These are the compliance gaps, conflicts first.",
    recommended_not_adopted: "<b>Recommendations not adopted</b> shows the <i>should</i> and <i>may</i> rules the P&amp;Ps don't fully cover. Leaving one out isn't a gap, but you may want to adopt it.",
    context_not_reflected: "<b>Context not reflected</b> shows the scope and exemption rules the P&amp;Ps don't reflect. They are background, not gaps.",
    covered: "<b>Covered</b> shows the rules, of any tier, where every part is met by a quoted P&amp;P clause.",
    all: "<b>All</b> shows every rule I've checked, in every group.",
  },
  review: {
    all: "<b>Reviewed or not</b> shows every check, whether or not you've decided on it.",
    todo: "<b>Still to review</b> shows the checks you haven't accepted or changed yet.",
    done: "<b>Reviewed</b> shows the checks you've accepted or changed, with your notes.",
  },
  policy: (p) => p
    ? `Now showing only the checks whose suggested home is <b>${h(p)}</b>: the P&amp;P where I'd put the change, from my explanation or the policy I cited most.`
    : "<b>Every policy</b> shows the checks for every suggested home.",
  gpchanged: "These checks read a P&amp;P that was replaced or retired after they were checked. Check them again in step 3 to judge them on the current version.",
};
const reedFilter = (html) => html && reedHold(html, "idle", 15000);

// ------------------------------------------------------------ API and passcode
function passcode() { return sessionStorage.getItem("readily-pass") || ""; }
function setLock() {
  const open = !!passcode();
  $("#lock").textContent = open ? "Unlocked" : "Locked";
  $("#lock").classList.toggle("open", open);
}
async function api(path, opt = {}) {
  const headers = {};
  if (passcode()) headers["X-Passcode"] = passcode();
  let body = opt.body;
  if (body && !(body instanceof FormData)) { headers["Content-Type"] = "application/json"; body = JSON.stringify(body); }
  const r = await fetch(path, { method: opt.method || (body !== undefined ? "POST" : "GET"), headers, body });
  if (r.status === 401 || (r.status === 403 && opt.method !== "GET")) {
    sessionStorage.removeItem("readily-pass"); setLock();
    const msg = (await r.json().catch(() => ({}))).detail || "Passcode needed";
    if (await askPasscode(msg)) return api(path, opt);
    throw new Error(msg);
  }
  if (!r.ok) {
    const msg = (await r.json().catch(() => ({}))).detail || r.statusText;
    alert(msg); throw new Error(msg);
  }
  const ct = r.headers.get("content-type") || "";
  return ct.includes("json") ? r.json() : r.text();
}
function askPasscode(msg) {
  return new Promise((resolve) => {
    const d = $("#dlg-unlock");
    $("#unlock-err").textContent = msg && msg !== "Passcode needed" ? msg : "";
    $("#unlock-code").value = "";
    d.showModal();
    d.onclose = async () => {
      if (d.returnValue !== "ok") return resolve(false);
      const code = $("#unlock-code").value;
      const r = await fetch("/api/unlock", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ passcode: code }) });
      if (r.ok) { sessionStorage.setItem("readily-pass", code); setLock(); resolve(true); }
      else { resolve(await askPasscode((await r.json().catch(() => ({}))).detail || "Wrong passcode")); }
    };
  });
}
async function needUnlock() { return passcode() ? true : askPasscode(); }

// ------------------------------------------------------------ tabs and steps
function showTab(t) {
  REED.tab = t; REED.until = 0;
  reedBack();
  $$(".tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === t));
  $$(".tab").forEach((s) => (s.hidden = s.id !== `tab-${t}`));
  if (t === "profile") loadJournal();
  if (t === "policies" && !P.list) loadPolicies();
}
function showStep(st) {
  S.step = st;
  $$("#steps li").forEach((li) => li.classList.toggle("on", li.dataset.step === st));
  $$(".step").forEach((d) => (d.hidden = d.id !== `step-${st}`));
  Promise.resolve(({ choose: loadChoose, rules: loadRules, check: loadCheck, gaps: loadGaps })[st]()).then(() => reedGuide(st), () => {});
}
function reedGuide(st) {
  if (S.step !== st) return;
  const parts = S.rules?.parts.length || 0, nrules = S.rules ? S.rules.parts.reduce((a, p) => a + p.rules.length, 0) : 0;
  if (st === "choose") return reedTab("guide", "Tell me what to read in this Guide: all of it, only the parts marked “Updated”, or sections you pick. Reading is free; I ask before anything billed.");
  if (st === "rules") return reedTab("guide", parts ? `I turned ${nn(parts, "part")} into ${nn(nrules, "rule")}. Each one is a thing the Guide asks of the plan, written as a question a P&amp;P should answer. Fix anything I misread before I check.` : "No rules yet. Pick the parts in step 1 and I'll pull the rules out.");
  if (st === "check") {
    const e = S.checkEst, n = e ? e.new + e.stale : 0;
    return reedTab("guide", n ? `${nn(n, "rule")} ${n === 1 ? "is" : "are"} ready for me to check, for about ${usd(e.usd)}. For every element I quote the P&amp;P, so you can see exactly why.` : "Everything you picked is already checked. The results are in step 4.");
  }
  const R = S.results;
  if (!R || !R.rows.length) return reedTab("guide", "Nothing checked yet. Step 3 is where I check the rules against the P&amp;Ps.");
  const pch = R.rows.filter((r) => r.policy_changed?.length).length;
  if (pch) return reedTab("guide", `${nn(pch, "check")} of mine read a P&amp;P that has changed since. Let me check ${pch === 1 ? "it" : "them"} again in step 3.`, "concern");
  const g = R.counts.gaps;
  reedTab("guide", g ? `I checked ${nn(R.rows.length, "rule")} and found <b>${nn(g, "mandatory gap")}</b>. You've reviewed ${R.reviewed} of ${R.rows.length}. Accept my verdict or change it; your call is what goes in the report.` : `I checked ${nn(R.rows.length, "rule")} and every mandatory one is covered.`, g ? "idle" : "happy");
}
function stepCounts() {
  const set = (st, txt) => { const li = $(`#steps li[data-step=${st}]`); $(".count", li)?.remove(); if (txt) li.insertAdjacentHTML("beforeend", `<span class="count">${h(txt)}</span>`); };
  if (S.rules) { const n = S.rules.parts.reduce((a, p) => a + p.rules.length, 0); set("choose", `${S.rules.parts.length} parts`); set("rules", `${n} rules`); }
  if (S.results) { set("gaps", `${S.results.counts.gaps} gaps · ${S.results.reviewed} reviewed`); set("check", `${S.results.rows.length} checked`); }
}

// ------------------------------------------------------------ guides
async function loadGuides(select) {
  S.guides = await api("/api/guides");
  if (select) S.gid = select;
  if (!S.gid || !S.guides.find((g) => g.id === S.gid)) S.gid = (S.guides[0] || {}).id;
  $("#guide-pick").innerHTML = S.guides.map((g) => `<option value="${h(g.id)}" ${g.id === S.gid ? "selected" : ""}>${h(g.title)}${g.status !== "ready" ? ` (${h(g.status)})` : ""}</option>`).join("");
  await guideChanged();
}
async function guideChanged() {
  S.outline = S.plan = S.rules = S.results = S.checkEst = null;
  S.choice = { mode: "markers", marker: null, sections: new Set() };
  const g = await api(`/api/guides/${S.gid}`);
  $("#guide-info").textContent = g.status === "ready" ? `${g.pages || "?"} pages · ${g.program ? `program ${g.program} · ` : ""}added ${g.added}` : `${g.status}${g.error ? `: ${g.error}` : ""}`;
  if (g.status !== "ready") { $$(".step").forEach((d) => (d.innerHTML = "")); return; }
  [S.rules, S.results] = await Promise.all([api(`/api/guides/${S.gid}/rules`), api(`/api/guides/${S.gid}/results`)]);
  stepCounts();
  showStep(S.results.rows.length ? "gaps" : (S.rules.parts.length ? "rules" : "choose"));
}

// ------------------------------------------------------------ step 1: choose parts
async function loadChoose() {
  const el = $("#step-choose");
  if (!S.outline) { el.innerHTML = `<p class="muted">Reading the Guide's outline…</p>`; S.outline = await api(`/api/guides/${S.gid}/outline`); }
  if (S.choice.marker === null) S.choice.marker = (S.outline.markers[0] || {}).label || "";
  const g = S.rules?.guide || {};
  const ch = g.chosen || {};
  const cur = S.rules?.parts.length
    ? `<div class="note">Working set now: <b>${S.rules.parts.length} parts</b> (${h(ch.mode === "markers" ? `updated markers: ${ch.marker || "all"}` : ch.mode === "full" ? "full sweep" : "chosen sections")}${ch.note ? `, ${h(ch.note)}` : ""}). Extracting a new choice replaces the working set. Parts already extracted are reused for free, and their rules, checks and your decisions are kept.</div>`
    : `<div class="note">No rules yet. Choose what to check, then extract rules.</div>`;
  const mk = S.outline.markers;
  el.innerHTML = `${cur}
    <div class="modes">
      <label class="mode ${S.choice.mode === "markers" ? "on" : ""}"><input type="radio" name="mode" value="markers" ${S.choice.mode === "markers" ? "checked" : ""}><b>Updated parts only</b>
        <span class="muted">Only the text DHCS marked "(Updated …)". The usual choice when a new version comes out.</span></label>
      <label class="mode ${S.choice.mode === "full" ? "on" : ""}"><input type="radio" name="mode" value="full" ${S.choice.mode === "full" ? "checked" : ""}><b>Full sweep</b>
        <span class="muted">Every section of the Guide. For a first review of a Guide, or a yearly audit.</span></label>
      <label class="mode ${S.choice.mode === "sections" ? "on" : ""}"><input type="radio" name="mode" value="sections" ${S.choice.mode === "sections" ? "checked" : ""}><b>Choose sections</b>
        <span class="muted">Tick the sections you want, for example after a finding in one area.</span></label>
    </div>
    <div id="mode-detail"></div>
    <div id="plan"></div>`;
  $$("input[name=mode]", el).forEach((r) => r.onchange = () => { S.choice.mode = r.value; loadChoose(); });
  const md = $("#mode-detail");
  if (S.choice.mode === "markers") {
    md.innerHTML = mk.length
      ? `<label>Marker <select id="marker-pick" style="width:auto;display:inline-block;margin-left:8px">${mk.map((m) => `<option ${m.label === S.choice.marker ? "selected" : ""}>${h(m.label)}</option>`).join("")}<option value="" ${S.choice.marker === "" ? "selected" : ""}>Any marker</option></select></label>`
      : `<div class="note warn">This Guide has no "(Updated …)" markers that the reader found. Use a full sweep or choose sections.</div>`;
    $("#marker-pick")?.addEventListener("change", (e) => { S.choice.marker = e.target.value; refreshPlan(); });
  } else if (S.choice.mode === "sections") {
    md.innerHTML = `<p class="muted">Sections with marked text show the marker. Ticking a section includes everything under it.</p>
      <div class="outline">${S.outline.outline.filter((o) => o.words > 15).map((o) => `
        <label class="l${o.level}"><input type="checkbox" value="${h(o.id)}" ${S.choice.sections.has(o.id) ? "checked" : ""}>
          <span>${h(o.title)}${o.marked.map((m) => `<span class="tag">${h(m)}</span>`).join("")}</span>
          <span class="meta">${pages(o.pages)} · ${o.words.toLocaleString()} words</span></label>`).join("")}</div>`;
    $$(".outline input", md).forEach((c) => c.onchange = () => { c.checked ? S.choice.sections.add(c.value) : S.choice.sections.delete(c.value); refreshPlan(); });
  } else md.innerHTML = "";
  refreshPlan();
}
let planTimer;
function refreshPlan() {
  clearTimeout(planTimer);
  planTimer = setTimeout(async () => {
    const body = { mode: S.choice.mode, marker: S.choice.marker || null, sections: [...S.choice.sections] };
    $("#plan").innerHTML = `<p class="muted">Working out the parts…</p>`;
    S.plan = await api(`/api/guides/${S.gid}/plan`, { body });
    const p = S.plan;
    $("#plan").innerHTML = !p.parts.length ? `<p class="muted">Nothing chosen yet.</p>` : `
      <div class="cost">
        <div><div class="muted small">Parts</div><div class="big">${p.parts.length}</div><div class="small">${p.words.toLocaleString()} words</div></div>
        <div><div class="muted small">Already extracted (free)</div><div class="big">${p.parts.length - p.new_parts}</div></div>
        <div><div class="muted small">Extract rules, ${p.new_parts} new parts</div><div class="big">${p.new_parts ? usdRange(p.extract_usd) : "$0.00"}</div><div class="small muted">one read per part</div></div>
        <div><div class="muted small">Then check about ${p.rules_expected} new rules</div><div class="big">${p.new_parts ? usdRange(p.check_usd) : "$0.00"}</div><div class="small muted">mandatory rules only – every rule</div></div>
        <div style="margin-left:auto"><button id="btn-extract">${p.new_parts ? "Extract rules" : "Use these parts"}</button></div>
      </div>
      <div class="scroll"><table><thead><tr><th>Part</th><th>Title</th><th>Pages</th><th>Words</th><th></th></tr></thead><tbody>
        ${p.parts.map((x) => `<tr><td>${h(x.id)}</td><td>${h(x.title)}${x.marker ? `<span class="tag">${h(x.marker)}</span>` : ""}</td><td>${pages(x.pages)}</td><td>${x.words}</td><td>${x.done ? `<span class="tag grey">extracted</span>` : ""}</td></tr>`).join("")}
      </tbody></table></div>`;
    $("#btn-extract")?.addEventListener("click", startExtract);
  }, 150);
}
async function startExtract() {
  const p = S.plan;
  if (p.new_parts && !confirm(`Ask Reed to extract rules from ${p.new_parts} new parts?\nAbout ${usdRange(p.extract_usd)}, billed to the company key.`)) return;
  if (!(await needUnlock())) return;
  const job = await api(`/api/guides/${S.gid}/extract`, { body: { mode: S.choice.mode, marker: S.choice.marker || null, sections: [...S.choice.sections] } });
  watchJob(job, async () => { await guideChanged(); showStep("rules"); });
}

// ------------------------------------------------------------ step 2: rules
async function loadRules() {
  if (!S.rules) S.rules = await api(`/api/guides/${S.gid}/rules`);
  const f = S.ruleFilter, el = $("#step-rules");
  if (!S.rules.parts.length) { el.innerHTML = `<div class="note">No rules yet. <button class="link" id="go-choose">Choose parts and extract rules in step 1</button>.</div>`; $("#go-choose").onclick = () => showStep("choose"); return; }
  const all = S.rules.parts.flatMap((p) => p.rules);
  const tc = (t) => all.filter((r) => r.tier === t).length;
  el.innerHTML = `
    <div class="note">Each rule is one thing the Guide asks of the plan, written as a question the P&amp;P should answer. Every Guide sentence in a part is either used by a rule or ruled out with a reason, so nothing is skipped without saying why. Edit, delete or add rules before checking.</div>
    <div class="toolbar">
      <div class="chips">${["all", "gap", "recommended", "context"].map((t) => `<button class="chip ${f.tier === t ? "on" : ""}" data-tier="${t}">${t === "all" ? `All ${all.length}` : `${TNAME[t]} ${tc(t)}`}</button>`).join("")}</div>
      <input type="search" id="rule-q" placeholder="Search rules" value="${h(f.q)}">
      <label style="margin:0"><input type="checkbox" id="rule-flagged" ${f.flagged ? "checked" : ""}> Only rules flagged by the number check (${all.filter((r) => r.review_flags?.length).length})</label>
      <span style="margin-left:auto"></span>
      <a href="/api/guides/${S.gid}/rules.docx" title="Every rule with the Guide's own words and page, without Reed's checks"><button class="ghost" type="button">Export rules (Word)</button></a>
    </div>
    <div id="rule-parts"></div>`;
  $$(".chip", el).forEach((b) => b.onclick = () => { f.tier = b.dataset.tier; loadRules(); reedFilter(FILTER_SAYS.tier[f.tier]); });
  $("#rule-q").oninput = (e) => { f.q = e.target.value; renderRuleParts(); };
  $("#rule-flagged").onchange = (e) => { f.flagged = e.target.checked; renderRuleParts(); if (f.flagged) reedFilter(FILTER_SAYS.flagged); };
  renderRuleParts();
}
function ruleMatches(r) {
  const f = S.ruleFilter;
  if (f.tier !== "all" && r.tier !== f.tier) return false;
  if (f.flagged && !r.review_flags?.length) return false;
  if (f.q && !`${r.id} ${r.question} ${r.obligation} ${(r.elements || []).join(" ")}`.toLowerCase().includes(f.q.toLowerCase())) return false;
  return true;
}
function renderRuleParts() {
  const open = new Set($$("#rule-parts details.part[open]").map((d) => d.dataset.key));
  $("#rule-parts").innerHTML = S.rules.parts.map((p) => {
    const rs = p.rules.filter(ruleMatches);
    if (!rs.length && (S.ruleFilter.q || S.ruleFilter.flagged || S.ruleFilter.tier !== "all")) return "";
    return `<details class="part" data-key="${h(p.key)}" ${open.has(p.key) || S.ruleFilter.q ? "open" : ""}>
      <summary><b>${h(p.title)}</b> <span class="muted">· ${pages(p.pages)} · ${p.words} words · ${nn(p.rules.length, "rule")}${p.rulings.length ? ` · ${nn(p.rulings.length, "sentence")} ruled out` : ""}</span>
        ${p.marker ? `<span class="tag">${h(p.marker)}</span>` : ""}${p.unresolved.length ? `<span class="tag flag">${p.unresolved.length} sentences not accounted for</span>` : ""}</summary>
      <div class="part-body">
        ${rs.map(ruleHtml).join("") || `<p class="muted">No rules in this part.</p>`}
        <p><button class="link" data-add="${h(p.key)}">+ Add a rule to this part</button></p>
        ${p.rulings.length ? `<details><summary class="muted">Sentences ruled out (${p.rulings.length}): not a requirement for the plan</summary>
          ${p.rulings.map((x) => `<div class="src"><span class="pg">${h(x.id)}${x.page ? ` · p. ${x.page}` : ""} · <b>${h(x.ruling)}</b>: ${h(x.reason)}</span><br>${h(x.text || "")}</div>`).join("")}</details>` : ""}
        ${p.unresolved.length ? `<div class="note warn">${p.unresolved.map(h).join("<br>")}</div>` : ""}
      </div></details>`;
  }).join("") || `<p class="muted">No rules match.</p>`;
  $$("[data-edit]").forEach((b) => b.onclick = () => openRule(b.dataset.edit));
  $$("[data-del]").forEach((b) => b.onclick = () => deleteRule(b.dataset.del));
  $$("[data-add]").forEach((b) => b.onclick = () => openRule(null, b.dataset.add));
}
function ruleHtml(r) {
  return `<div class="rule">
    <div class="acts"><button class="link" data-edit="${h(r.id)}">Edit</button><button class="link" data-del="${h(r.id)}" style="color:var(--no)">Delete</button></div>
    <div><span class="badge s-${r.tier}">${TNAME[r.tier]}</span> <span class="muted small">${h(r.strength)} · ${h(r.id)}</span>
      ${r.checked ? (r.stale ? `<span class="tag flag">changed since its check</span>` : `<span class="tag grey">checked</span>`) : ""}
      ${r.edited ? `<span class="tag">edited ${h(r.edited)}</span>` : ""}${r.origin === "added by Alex" ? `<span class="tag">added by you</span>` : ""}</div>
    <div class="q">${h(r.question)}</div>
    ${r.review_flags?.length ? `<div class="note warn small">Check this rule: ${r.review_flags.map(h).join("; ")} (a number, unit or month in the rule is not in its Guide sentences)</div>` : ""}
    <details><summary>Elements, Guide text and other words</summary>
      <p class="small"><b>The Guide requires:</b> ${h(r.obligation)}</p>
      <b class="small">Elements (all must be met for "covered")</b><ul class="tight small">${(r.elements || []).map((e) => `<li>${h(e)}</li>`).join("")}</ul>
      ${r.aliases?.length ? `<p class="small"><b>Other words searched:</b> ${r.aliases.map(h).join(", ")}</p>` : ""}
      ${r.scope ? `<p class="small"><b>Applies to:</b> ${h(r.scope)}</p>` : ""}
      ${r.source_text.map((s) => `<div class="src"><span class="pg">${h(s.id)}${s.page ? ` · p. ${s.page}` : ""}</span><br>${h(s.text)}</div>`).join("")}
    </details></div>`;
}
function findRule(id) { for (const p of S.rules.parts) for (const r of p.rules) if (r.id === id) return r; return null; }
function openRule(id, part) {
  const r = id ? findRule(id) : { question: "", obligation: "", elements: [], aliases: [], strength: "must" };
  S.editing = { id, part };
  $("#rule-title").textContent = id ? `Edit rule ${id}` : `Add a rule to ${part}`;
  $("#rule-question").value = r.question; $("#rule-obligation").value = r.obligation || "";
  $("#rule-elements").value = (r.elements || []).join("\n"); $("#rule-strength").value = r.strength;
  $("#rule-aliases").value = (r.aliases || []).join(", ");
  $("#dlg-rule").showModal();
}
async function saveRule() {
  const body = {
    question: $("#rule-question").value.trim(), obligation: $("#rule-obligation").value.trim(),
    elements: $("#rule-elements").value.split("\n").map((s) => s.trim()).filter(Boolean),
    strength: $("#rule-strength").value, aliases: $("#rule-aliases").value.split(",").map((s) => s.trim()).filter(Boolean),
  };
  if (!(await needUnlock())) return;
  const { id, part } = S.editing;
  if (id) await api(`/api/guides/${S.gid}/rules/${encodeURIComponent(id)}`, { method: "PUT", body });
  else await api(`/api/guides/${S.gid}/parts/${encodeURIComponent(part)}/rules`, { body });
  S.rules = null; S.results = null; await loadRules();
  S.results = await api(`/api/guides/${S.gid}/results`); stepCounts();
}
async function deleteRule(id) {
  if (!confirm(`Delete rule ${id}? Its check and your decision on it will no longer be shown.`)) return;
  if (!(await needUnlock())) return;
  await api(`/api/guides/${S.gid}/rules/${encodeURIComponent(id)}`, { method: "DELETE" });
  S.rules = null; await loadRules(); S.results = await api(`/api/guides/${S.gid}/results`); stepCounts();
}

// ------------------------------------------------------------ step 3: check
async function loadCheck() {
  const el = $("#step-check");
  const t = [...S.checkTiers];
  S.checkEst = t.length ? await api(`/api/guides/${S.gid}/check/estimate`, { body: { tiers: t } }) : null;
  const e = S.checkEst, tc = e?.tier_counts || {};
  const n = e ? e.new + e.stale : 0;
  el.innerHTML = `
    <div class="note">Each rule is searched in the Medi-Cal P&amp;Ps (${h(S.rules?.guide?.program ? `${S.rules.guide.program} policies first, then the rest` : "all policies")}), including the other words it lists. Reed reads the best clauses with their whole policy items and the matching Procedure, and judges each element with an exact quote. Quotes are checked against the policy text. If something is missing, Reed takes a second look in the policy it names.</div>
    <h3>Which rules to check</h3>
    ${["gap", "recommended", "context"].map((k) => `<label><input type="checkbox" data-tier="${k}" ${S.checkTiers.has(k) ? "checked" : ""}> <b>${TNAME[k]}</b> (${tc[k] ?? "…"} rules) <span class="muted">${{ gap: "must, must not, expected: a missing one is a compliance gap", recommended: "should, may: a missing one is a recommendation not adopted", context: "scope and exemptions: background to the other rules" }[k]}</span></label>`).join("")}
    ${e ? `<div class="cost">
      <div><div class="muted small">To check</div><div class="big">${n}</div><div class="small">${e.new} new · ${e.stale} changed since check (rule or P&amp;P)</div></div>
      <div><div class="muted small">Already checked (kept)</div><div class="big">${e.done}</div></div>
      <div><div class="muted small">Cost</div><div class="big">${usd(e.usd)}</div><div class="small muted">about $0.025 a rule</div></div>
      <div style="margin-left:auto"><button id="btn-check" ${n ? "" : "disabled"}>${n ? `Check ${nn(n, "rule")}` : "Nothing new to check"}</button></div></div>` : ""}`;
  $$("input[data-tier]", el).forEach((c) => c.onchange = () => { c.checked ? S.checkTiers.add(c.dataset.tier) : S.checkTiers.delete(c.dataset.tier); loadCheck(); });
  $("#btn-check")?.addEventListener("click", async () => {
    if (!confirm(`Ask Reed to check ${nn(n, "rule")} against the policies?\nAbout ${usd(e.usd)}, billed to the company key.`)) return;
    if (!(await needUnlock())) return;
    const job = await api(`/api/guides/${S.gid}/check`, { body: { tiers: [...S.checkTiers] } });
    watchJob(job, async () => { S.results = await api(`/api/guides/${S.gid}/results`); S.rules = await api(`/api/guides/${S.gid}/rules`); stepCounts(); showStep("gaps"); });
  });
}

// ------------------------------------------------------------ step 4: gaps
async function loadGaps() {
  if (!S.results) S.results = await api(`/api/guides/${S.gid}/results`);
  const R = S.results, f = S.gapFilter, el = $("#step-gaps");
  if (!R.rows.length) { el.innerHTML = `<div class="note">Nothing checked yet. ${S.rules?.parts.length ? `<button class="link" id="go-next">Check the rules in step 3</button>` : `<button class="link" id="go-next">Start in step 1: choose parts</button>`}.</div>`; $("#go-next").onclick = () => showStep(S.rules?.parts.length ? "check" : "choose"); return; }
  const homes = [...new Set(R.rows.flatMap((r) => r.home))].sort();
  const pch = R.rows.filter((r) => r.policy_changed?.length).length;
  el.innerHTML = `
    ${pch ? `<div class="note warn">${nn(pch, "check")} read a P&amp;P that was replaced or retired after ${pch === 1 ? "it was" : "they were"} checked. <button id="btn-gpcheck">Check ${pch === 1 ? "it" : "them"} again in step 3</button> ${f.pchanged ? `<button class="link" id="btn-gpshow">Show every check</button>` : `<button class="link" id="btn-gpshow">Show them</button>`}</div>` : ""}
    ${R.unchecked ? `<div class="note">${R.unchecked} rules are not checked yet (for example recommendations and context). <button class="link" id="go-check">Check them in step 3</button>.</div>` : ""}
    <div class="toolbar">
      <div class="chips">${Object.keys(GNAME).map((g) => `<button class="chip ${f.group === g ? "on" : ""}" data-group="${g}">${GNAME[g]} ${R.counts[g]}</button>`).join("")}<button class="chip ${f.group === "all" ? "on" : ""}" data-group="all">All ${R.rows.length}</button></div>
    </div>
    <div class="toolbar">
      <select id="gap-policy"><option value="">Every policy</option>${homes.map((p) => `<option ${f.policy === p ? "selected" : ""}>${h(p)}</option>`).join("")}</select>
      <select id="gap-review">${[["all", "Reviewed or not"], ["todo", "Still to review"], ["done", "Reviewed"]].map(([v, t]) => `<option value="${v}" ${f.review === v ? "selected" : ""}>${t}</option>`).join("")}</select>
      <input type="search" id="gap-q" placeholder="Search requirements and findings" value="${h(f.q)}">
      <span class="muted">${R.reviewed} of ${R.rows.length} reviewed</span>
      <span style="margin-left:auto"></span>
      <a href="/api/guides/${S.gid}/results.csv"><button class="ghost" type="button">Export CSV</button></a>
      <button class="ghost" id="btn-mail">Draft email</button>
    </div>
    <div id="gap-cards"></div>`;
  $$(".chip", el).forEach((b) => b.onclick = () => { f.group = b.dataset.group; f.pchanged = false; loadGaps(); reedFilter(FILTER_SAYS.group[f.group]); });
  $("#gap-policy").onchange = (e) => { f.policy = e.target.value; renderCards(); reedFilter(FILTER_SAYS.policy(f.policy)); };
  $("#gap-review").onchange = (e) => { f.review = e.target.value; renderCards(); reedFilter(FILTER_SAYS.review[f.review]); };
  $("#gap-q").oninput = (e) => { f.q = e.target.value; renderCards(); };
  $("#btn-mail").onclick = openMail;
  $("#btn-gpcheck")?.addEventListener("click", () => showStep("check"));
  $("#btn-gpshow")?.addEventListener("click", () => { f.pchanged = !f.pchanged; if (f.pchanged) f.group = "all"; loadGaps(); reedFilter(f.pchanged ? FILTER_SAYS.gpchanged : FILTER_SAYS.group.all); });
  $("#go-check")?.addEventListener("click", () => { S.checkTiers = new Set(["gap", "recommended"]); showStep("check"); });
  renderCards();
}
function shownRows() {
  const f = S.gapFilter;
  return S.results.rows.filter((r) => (f.group === "all" || r.group === f.group)
    && (!f.pchanged || !!r.policy_changed?.length)
    && (!f.policy || r.home.includes(f.policy))
    && (f.review === "all" || (f.review === "done") === !!r.decision)
    && (!f.q || `${r.id} ${r.question} ${r.explanation} ${r.guide}`.toLowerCase().includes(f.q.toLowerCase())));
}
function renderCards() {
  const rows = shownRows();
  $("#gap-cards").innerHTML = rows.map(cardHtml).join("") || `<p class="muted">Nothing here.</p>`;
  $$("#gap-cards .card").forEach((c) => {
    const id = c.dataset.id;
    $("[data-accept]", c)?.addEventListener("click", () => decide(id, "accept", null, $("textarea", c).value));
    $("[data-change]", c)?.addEventListener("click", () => {
      const v = $("select", c).value;
      if (!v) return alert("Pick the verdict you think is right.");
      decide(id, "change", v, $("textarea", c).value);
    });
    $("[data-undo]", c)?.addEventListener("click", () => decide(id, "undo", null, ""));
  });
}
function cardHtml(r) {
  const d = r.decision;
  const els = r.elements.map((e) => {
    const cit = r.citations.find((c) => c.clause_id === e.clause_id);
    return `<tr><td class="st-${h(e.status)}" style="white-space:nowrap">${h((e.status || "").replace("_", " "))}</td><td>${h(e.element)}</td>
      <td class="quote">${e.quote ? `“${h(e.quote)}”<br><span class="muted small">${h(e.clause_id)}${cit ? ` · ${h(cit.title)} · ${pages(cit.pages)}` : ""} · ${gotoBtn(e.clause_id)}${e.quote_verified === false ? ` · <b style="color:var(--no)">quote not found in the policy</b>` : ""}</span>` : `<span class="muted">no clause</span>`}
      ${e.note ? `<div class="small muted">${h(e.note)}</div>` : ""}</td></tr>`;
  }).join("");
  return `<div class="card ${d ? "done" : ""}" data-id="${h(r.id)}">
    <div class="head"><span class="badge v-${r.verdict}">${VNAME[r.verdict]}</span>
      ${d && d.verdict !== r.model_verdict ? `<span class="small">Reed said ${VNAME[r.model_verdict]}</span>` : ""}
      <span class="badge s-${r.tier}">${TNAME[r.tier]}</span><span>${h(r.strength)} · ${h(r.id)}</span>
      ${r.stale ? `<span class="tag flag">rule changed since this check</span>` : ""}
      ${r.home.length ? `<span class="home" style="margin-left:auto">Suggested home: <b>${r.home.map(h).join(", ")}</b></span>` : ""}</div>
    <div class="q">${h(r.question)}</div>
    ${r.policy_changed?.length ? `${polChanged(r.policy_changed, "check")}Run step 3 (Check policies) again to re-check it: it is counted there as changed.</div>` : ""}
    <details class="small"><summary class="muted">${h(r.guide)}</summary>${r.source_text.map((s) => `<div class="src"><span class="pg">${h(s.id)}${s.page ? ` · p. ${s.page}` : ""}</span><br>${h(s.text)}</div>`).join("")}</details>
    <div class="expl">${h(r.explanation)}</div>
    ${r.general_only?.length ? `<div class="note small">Met only by a general clause (not ECM-specific): ${r.general_only.map(h).join(", ")}</div>` : ""}
    <table><thead><tr><th>Status</th><th>Element</th><th>Policy evidence</th></tr></thead><tbody>${els}</tbody></table>
    <div class="decide">${d ? `<div class="decided">You ${d.action === "accept" ? "accepted" : "changed the verdict to"} <b>${VNAME[d.verdict]}</b> · ${h(d.t)}${d.note ? `<br>Note: ${h(d.note)}` : ""}</div><button class="ghost" data-undo>Undo</button>` : `
      <textarea rows="2" placeholder="Note (optional): why, or what to do"></textarea>
      <button data-accept>Accept</button>
      <select><option value="">Change verdict to…</option>${Object.keys(VNAME).filter((v) => v !== r.model_verdict).map((v) => `<option value="${v}">${VNAME[v]}</option>`).join("")}</select>
      <button class="ghost" data-change>Save change</button>`}</div>
  </div>`;
}
async function decide(id, action, verdict, note) {
  if (!(await needUnlock())) return;
  await api(`/api/guides/${S.gid}/decisions/${encodeURIComponent(id)}`, { body: { action, verdict, note } });
  const y = window.scrollY;
  S.results = await api(`/api/guides/${S.gid}/results`); stepCounts(); await loadGaps(); window.scrollTo(0, y);
}

// ------------------------------------------------------------ questionnaire
const Q = { id: null, list: [], v: null, filter: { show: "all", q: "" }, picks: {}, est: null };
const QSHOW = { all: "All", todo: "To approve", done: "Approved", no: "Answer No", yes: "Answer Yes", pchanged: "P&P changed" };

async function loadQuestionnaires(select) {
  Q.list = await api("/api/questionnaires");
  if (select) Q.id = select;
  if (!Q.id || !Q.list.find((q) => q.id === Q.id)) Q.id = (Q.list[0] || {}).id;
  $("#q-pick").innerHTML = Q.list.map((q) => `<option value="${h(q.id)}" ${q.id === Q.id ? "selected" : ""}>${h(q.title)}${q.status !== "ready" ? ` (${h(q.status)})` : ""}</option>`).join("");
  if (Q.id) await qChanged(); else $("#q-cards").innerHTML = `<p class="muted">No questionnaire yet. Upload one.</p>`;
}
async function qChanged() {
  Q.picks = {}; Q.est = null;
  $("#q-cards").innerHTML = `<p class="muted">Loading the answers…</p>`;
  Q.v = await api(`/api/questionnaires/${Q.id}`);
  const m = Q.v.meta;
  $("#q-info").textContent = m.status === "ready" ? `${m.apl ? `${m.apl} · ` : ""}added ${m.added}` : `${m.status}${m.error ? `: ${m.error}` : ""}`;
  if (Q.v.counts.answered < Q.v.counts.questions) Q.est = await api(`/api/questionnaires/${Q.id}/estimate`, { body: {} });
  renderQ();
}
function qCounts() {
  const rows = Q.v.rows, a = rows.filter((r) => r.answered);
  Q.v.counts = { questions: rows.length, answered: a.length, approved: rows.filter((r) => r.review).length,
    yes: a.filter((r) => r.answer === "Yes").length, no: a.filter((r) => r.answer === "No").length,
    policy_changed: a.filter((r) => r.policy_changed?.length).length };
  Q.v.form.ready = Q.v.form.has_form && rows.length > 0 && rows.every((r) => r.review);
}
function renderQ() { renderQHead(); renderQCards(); }
function reedQ() {
  const v = Q.v, c = v.counts, m = v.meta;
  const title = (Q.list.find((q) => q.id === Q.id) || {}).title || "this questionnaire";
  if (m.status === "failed") return reedTab("questionnaire", `I couldn't read <b>${h(title)}</b>.${m.error ? ` ${h(m.error)}` : ""}`, "concern");
  if (m.status !== "ready") return reedTab("questionnaire", `I'm still reading <b>${h(title)}</b>.`, "thinking");
  if (c.policy_changed) return reedTab("questionnaire", `${nn(c.policy_changed, "answer")} of mine read a P&amp;P that has changed since. I can answer ${c.policy_changed === 1 ? "it" : "them"} again; I'll show you the cost first.`, "concern");
  const left = c.questions - c.approved;
  if (c.answered < c.questions) return reedTab("questionnaire", `${nn(c.questions - c.answered, "question")} ${c.questions - c.answered === 1 ? "isn't" : "aren't"} answered yet. Press <b>Answer</b> and I'll do it for about ${usd(Q.est?.usd)}. I always ask before spending.`);
  if (!left) return reedTab("questionnaire", `All ${c.questions} approved. ${v.form.has_form ? "Your filled form is ready to download." : "Export the CSV to send it on."}`, "happy");
  reedTab("questionnaire", `I've answered all ${c.questions}: <b>${c.yes} Yes</b> and <b>${c.no} No</b>. Each card shows the clauses I read and the ones I'd cite. Check them, then approve.${c.approved ? ` ${c.approved} approved, ${left} to go.` : ""}`);
}
function renderQHead() {
  const v = Q.v, c = v.counts, m = v.meta, f = Q.filter;
  reedQ();
  const left = c.questions - c.approved;
  const formBtn = !v.form.has_form
    ? `<span class="muted small">No fillable form for this one: use the CSV.</span>`
    : v.form.ready ? `<a href="/api/questionnaires/${Q.id}/form.pdf"><button type="button">Download the filled form</button></a>`
    : `<button type="button" disabled title="Approve every question first">Download the filled form</button><span class="muted small">${left} left to approve</span>`;
  $("#q-summary").innerHTML = `
    ${m.apl_note ? `<div class="note warn">${h(m.apl_note)}</div>` : ""}
    ${m.form_note ? `<div class="note warn">${h(m.form_note)}</div>` : ""}
    ${c.policy_changed ? `<div class="note warn">${nn(c.policy_changed, "answer")} read a P&amp;P that was replaced or retired after it was answered. <button id="btn-qreanswer">Answer ${c.policy_changed === 1 ? "it" : "them"} again</button> <button class="link" id="btn-qpshow">Show them</button></div>` : ""}
    ${v.form.ready ? `<div class="note">Every question is approved. The form is filled from your decisions: <b>Yes</b> where the P&amp;Ps cover the requirement, <b>No</b> otherwise, with the citations you ticked.</div>` : ""}
    <div class="cost">
      <div><div class="muted small">Approved</div><div class="big">${c.approved} of ${c.questions}</div><div class="bar small-bar"><i style="width:${c.questions ? Math.round(100 * c.approved / c.questions) : 0}%"></i></div></div>
      <div><div class="muted small">Answers</div><div class="big"><span style="color:var(--ok)">${c.yes} Yes</span> · <span style="color:var(--no)">${c.no} No</span></div><div class="small muted">${c.answered < c.questions ? `${c.questions - c.answered} not answered yet` : "Yes = the P&Ps fully cover it"}</div></div>
      ${Q.est && Q.est.count ? `<div><div class="muted small">Not answered yet</div><div class="big">${Q.est.count}</div><button id="btn-qanswer">Answer ${nn(Q.est.count, "question")} · about ${usd(Q.est.usd)}</button></div>` : ""}
      <div style="margin-left:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        ${formBtn}
        <a href="/api/questionnaires/${Q.id}/answers.csv"><button class="ghost" type="button">Export CSV</button></a>
        <button class="ghost" id="btn-qmail">Draft email</button>
      </div>
    </div>
    ${v.form.has_form ? `<p class="small muted">Form header: plan <b>${h(m.plan_name || "")}</b> · county <b>${h(m.county || "")}</b> <button class="link" id="btn-header">Edit</button></p>` : ""}`;
  const cnt = (k) => v.rows.filter((r) => qShowMatch(r, k)).length;
  $("#q-toolbar").innerHTML = `<div class="toolbar">
      <div class="chips">${Object.keys(QSHOW).filter((k) => k !== "pchanged" || cnt(k) || f.show === k).map((k) => `<button class="chip ${f.show === k ? "on" : ""}" data-show="${k}">${QSHOW[k]} ${cnt(k)}</button>`).join("")}
        ${Object.keys(VNAME).map((k) => `<button class="chip ${f.show === k ? "on" : ""}" data-show="${k}"><span class="dot v-${k}"></span>${VNAME[k]} ${cnt(k)}</button>`).join("")}</div>
      <input type="search" id="q-q" placeholder="Search questions, findings, policies" value="${h(f.q)}">
    </div>`;
  $$("#q-toolbar .chip").forEach((b) => b.onclick = () => { f.show = b.dataset.show; renderQ(); reedFilter(FILTER_SAYS.q[f.show]); });
  $("#q-q").oninput = (e) => { f.q = e.target.value; renderQCards(); };
  $("#btn-qanswer")?.addEventListener("click", () => qAnswer(null));
  $("#btn-qreanswer")?.addEventListener("click", () => qAnswer(v.rows.filter((r) => r.policy_changed?.length).map((r) => r.n)));
  $("#btn-qpshow")?.addEventListener("click", () => { f.show = "pchanged"; renderQ(); reedFilter(FILTER_SAYS.q.pchanged); });
  $("#btn-qmail").onclick = () => openMail("questionnaire");
  $("#btn-header")?.addEventListener("click", () => { $("#hd-plan").value = m.plan_name || ""; $("#hd-county").value = m.county || ""; $("#dlg-header").showModal(); });
}
function qShowMatch(r, k) {
  return k === "all" || (k === "pchanged" && !!r.policy_changed?.length) || (k === "todo" && r.answered && !r.review) || (k === "done" && !!r.review)
    || (k === "no" && r.answer === "No") || (k === "yes" && r.answer === "Yes") || (r.answered && r.verdict === k);
}
function renderQCards() {
  const f = Q.filter, q = f.q.toLowerCase();
  const rows = Q.v.rows.filter((r) => qShowMatch(r, f.show)
    && (!q || `q${r.n} ${r.question} ${r.explanation || ""} ${(r.options || []).map((o) => o.id).join(" ")}`.toLowerCase().includes(q)));
  $("#q-cards").innerHTML = rows.map(qCardHtml).join("") || `<p class="muted">Nothing here.</p>`;
  $$("#q-cards .card").forEach(wireQCard);
}
function picksOf(r) {
  if (r.review) return new Set(r.review.citations);
  if (!Q.picks[r.n]) Q.picks[r.n] = new Set(r.options.filter((o) => o.model).map((o) => o.id));
  return Q.picks[r.n];
}
function citeLine(r, ids) {   // the text that goes on the form's Citation line, as the server writes it
  const by = {};
  ids.forEach((i) => {
    const o = r.options.find((x) => x.id === i) || { policy: i.split(":")[0], pages: [] };
    let sec = i.includes(":") ? i.slice(i.indexOf(":") + 1) : i;
    if (sec.startsWith("def:")) sec = "Glossary: " + sec.slice(4);
    const p = o.pages || [];
    (by[o.policy] = by[o.policy] || []).push(sec + (p.length ? ` (${p[0] === p[p.length - 1] ? `p. ${p[0]}` : `pp. ${p[0]}-${p[p.length - 1]}`})` : ""));
  });
  return Object.entries(by).map(([pol, s]) => `${pol} ${s.join(", ")}`).join("; ");
}
function optHtml(r, o, on, locked, hide) {
  return `<label class="opt ${on ? "on" : ""} ${hide ? "hide" : ""}">
    <input type="checkbox" data-cite="${h(o.id)}" ${on ? "checked" : ""} ${locked ? "disabled" : ""}>
    <span><b>${h(o.id)}</b> <span class="cited-tag">Citation</span>${o.model ? `<span class="tag grey">Reed's pick</span>` : ""}
      <span class="muted small opt-meta">${h(o.title)} · ${pages(o.pages)}${o.general ? " · general clause" : ""}${o.how ? ` · read as ${h(o.how)}` : ""} · ${gotoBtn(o.id)}</span>
      ${o.quote ? `<span class="quote small">“${h(o.quote)}”</span>` : ""}
      ${o.text ? `<details class="small"><summary>Full clause</summary><div class="src">${h(o.text)}</div></details>` : ""}</span></label>`;
}
function qCardHtml(r) {
  if (!r.answered) {
    return `<div class="card" data-n="${r.n}"><div class="head"><b>Q${r.n}</b><span class="tag grey">not answered yet</span>${r.reference ? `<span>${h(r.reference)}</span>` : ""}
      <button class="ghost" data-answer style="margin-left:auto">Answer this question</button></div>
      <div class="q">${h(r.question)}</div></div>`;
  }
  const d = r.review, picks = picksOf(r);
  // one list: what is cited first, then Reed's other picks, then the rest Reed read
  const opts = [...r.options].sort((a, b) => (Number(picks.has(b.id)) - Number(picks.has(a.id))) || (Number(!!b.model) - Number(!!a.model)));
  const view = picks.size ? "cited" : "all";
  const els = r.elements.map((e) => `<tr><td class="st-${h(e.status)}" style="white-space:nowrap">${h((e.status || "").replace("_", " "))}</td><td>${h(e.element)}</td>
      <td class="quote">${e.quote ? `“${h(e.quote)}”<br><span class="muted small">${h(e.clause_id)} · ${gotoBtn(e.clause_id)}${e.quote_verified === false ? ` · <b style="color:var(--no)">quote not found in the policy</b>` : ""}</span>` : `<span class="muted">no clause</span>`}
      ${e.note ? `<div class="small muted">${h(e.note)}</div>` : ""}</td></tr>`).join("");
  const line = citeLine(r, [...picks]);
  const body = `
    ${r.apl_passage?.passage ? `<details class="small apl"><summary class="muted">What ${h(r.apl_passage.document || "the APL")} says${r.apl_passage.pages ? ` (${h(pages(r.apl_passage.pages))})` : ""}</summary><div class="src">${h(r.apl_passage.passage)}</div></details>` : ""}
    <div class="reason">
      <div class="box-title"><span class="reed-dot"></span>Reed's reasoning</div>
      <p>${h(r.explanation)}</p>
      ${r.general_only?.length ? `<div class="note small">Met only by a general clause (not hospice-specific): ${r.general_only.map(h).join(", ")}</div>` : ""}
      <details class="small parts"><summary>Reed's thought process (${nn(r.elements.length, "part")})</summary>
        <table><thead><tr><th>Status</th><th>Part</th><th>Policy evidence</th></tr></thead><tbody>${els}</tbody></table></details>
    </div>
    <details class="clauses">
      <summary><span class="box-title">Clauses Reed saw</span>
        <span class="tag">${nn(opts.length, "clause")}</span>
        <span class="tag cited"><span data-cited-n>${picks.size}</span> cited</span>
        <span class="muted small sum-hint">${d ? "as you approved them" : "open to check or change the citations"}</span></summary>
      <div class="clauses-body">
        <div class="viewbar">
          <button class="chip ${view === "cited" ? "on" : ""}" data-view="cited">Citations (<span data-cited-n>${picks.size}</span>)</button>
          <button class="chip ${view === "all" ? "on" : ""}" data-view="all">All clauses (${opts.length})</button>
          <span class="muted small">${d ? "Locked: undo the approval to change them." : "Ticked clauses go on the form. Tick or untick any of them."}</span>
        </div>
        ${opts.map((o) => optHtml(r, o, picks.has(o.id), !!d, view === "cited" && !picks.has(o.id))).join("") || `<p class="muted small">Reed read no clause for this question.</p>`}
      </div>
    </details>
    <div class="small formline">On the form: <b>${r.answer}</b> · Citation: <span>${h(line) || `<i class="muted">empty</i>`}</span></div>`;
  return `<div class="card ${d ? "done" : ""}" data-n="${r.n}">
    <div class="head"><b>Q${r.n}</b><span class="ans ans-${r.answer}">${r.answer}</span>
      <span class="badge v-${r.verdict}">${VNAME[r.verdict]}</span>
      ${d && d.verdict !== r.model_verdict ? `<span class="small">Reed said ${VNAME[r.model_verdict]}</span>` : ""}
      ${r.stale ? `<span class="tag flag">answer changed since you approved it</span>` : ""}
      ${r.reference ? `<span>${h(r.reference)}</span>` : ""}
      ${r.answer === "No" && r.home.length ? `<span class="home" style="margin-left:auto">Suggested home: <b>${r.home.map(h).join(", ")}</b></span>` : ""}</div>
    <div class="q">${h(r.question)}</div>
    ${r.policy_changed?.length ? `${polChanged(r.policy_changed, "answer")}The answer may be out of date. <button class="link" data-answer>Answer again</button> (you see the cost first)</div>` : ""}
    ${body}
    <div class="decide">${d ? `<div class="decided">You ${d.action === "accept" ? "approved" : "changed the verdict to"} <b>${VNAME[d.verdict]}</b> (${d.answer}) with ${nn(d.citations.length, "citation")} · ${h(d.t)}${d.note ? `<br>Note: ${h(d.note)}` : ""}</div><button class="ghost" data-undo>Undo</button>` : `
      <textarea rows="2" placeholder="Note (optional): why, or what to do"></textarea>
      <button data-accept>Approve</button>
      <select><option value="">Change verdict to…</option>${Object.keys(VNAME).filter((x) => x !== r.model_verdict).map((x) => `<option value="${x}">${VNAME[x]} (${x === "covered" ? "Yes" : "No"})</option>`).join("")}</select>
      <button class="ghost" data-change>Save change</button>`}</div>
  </div>`;
}
function wireQCard(c) {
  const n = +c.dataset.n, r = Q.v.rows.find((x) => x.n === n);
  $("[data-answer]", c)?.addEventListener("click", () => qAnswer([n]));
  $$("input[data-cite]", c).forEach((b) => b.onchange = () => {
    const p = picksOf(r); b.checked ? p.add(b.dataset.cite) : p.delete(b.dataset.cite);
    b.closest(".opt").classList.toggle("on", b.checked);
    $$("[data-cited-n]", c).forEach((x) => x.textContent = p.size);
    $(".formline span", c).innerHTML = h(citeLine(r, [...p])) || `<i class="muted">empty</i>`;
  });
  $$("[data-view]", c).forEach((btn) => btn.onclick = () => {   // the list is re-filtered only here, so unticking never makes a clause vanish
    const p = picksOf(r), cited = btn.dataset.view === "cited";
    $$("[data-view]", c).forEach((x) => x.classList.toggle("on", x === btn));
    $$("input[data-cite]", c).forEach((i) => i.closest(".opt").classList.toggle("hide", cited && !p.has(i.dataset.cite)));
  });
  const note = () => $("textarea", c)?.value || "";
  $("[data-accept]", c)?.addEventListener("click", () => qDecide(r, "accept", null, note()));
  $("[data-change]", c)?.addEventListener("click", () => {
    const v = $(".decide select", c).value;
    if (!v) return alert("Pick the verdict you think is right.");
    qDecide(r, "change", v, note());
  });
  $("[data-undo]", c)?.addEventListener("click", () => qDecide(r, "undo", null, ""));
}
async function qDecide(r, action, verdict, note) {
  if (!(await needUnlock())) return;
  const cites = [...picksOf(r)];
  const d = await api(`/api/questionnaires/${Q.id}/decisions/${r.n}`, { body: { action, verdict, citations: cites, note } });
  if (action === "undo") { Q.picks[r.n] = new Set(r.review.citations); r.review = null; }
  else r.review = d;
  r.verdict = r.review ? r.review.verdict : r.model_verdict;
  r.answer = r.verdict === "covered" ? "Yes" : "No";
  r.stale = false;
  qCounts();
  const y = window.scrollY;
  const card = $(`#q-cards .card[data-n="${r.n}"]`);
  if (card && qShowMatch(r, Q.filter.show)) { card.outerHTML = qCardHtml(r); wireQCard($(`#q-cards .card[data-n="${r.n}"]`)); }
  else card?.remove();
  const keep = $("#q-q") === document.activeElement, pos = keep ? $("#q-q").selectionStart : 0;
  renderQHead(); window.scrollTo(0, y);
  if (keep) { $("#q-q").focus(); $("#q-q").setSelectionRange(pos, pos); }
}
async function qAnswer(ns) {
  const e = await api(`/api/questionnaires/${Q.id}/estimate`, { body: { questions: ns } });
  if (!e.count) return alert("Nothing to answer.");
  if (!confirm(`Ask Reed to answer ${nn(e.count, "question")}?\nReed splits each question into its parts, searches the P&Ps and judges each part with a quote.\nAbout ${usd(e.usd)} (at most about ${usd(e.usd_high)}), billed to the company key.`)) return;
  if (!(await needUnlock())) return;
  const job = await api(`/api/questionnaires/${Q.id}/answer`, { body: { questions: ns } });
  watchJob(job, async () => { await loadQuestionnaires(Q.id); });
}
function buildQMail() {
  const which = $("#mail-which").value, m = Q.v.meta;
  const rows = Q.v.rows.filter((r) => r.answered && r.answer === "No" && (which === "all" || r.review));
  const byPol = {};
  rows.forEach((r) => { const k = r.home[0] || "Policy to be decided"; (byPol[k] = byPol[k] || []).push(r); });
  const parts = Object.keys(byPol).sort().map((p) => `${p}\n` + byPol[p].map((r) =>
    `Q${r.n}. [${VNAME[r.verdict]}] ${r.question}${r.reference ? `\n   Reference: ${r.reference}` : ""}\n   Finding: ${r.explanation}${r.review?.note ? `\n   My note: ${r.review.note}` : ""}`
  ).join("\n\n")).join("\n\n");
  $("#mail-subject").value = `${m.title}: ${nn(rows.length, "question")} our P&Ps do not fully cover`;
  $("#mail-body").value = rows.length ? `Hi,\n\nI went through the ${m.title}${m.apl && !m.title.includes(m.apl) ? ` (${m.apl})` : ""}. For the ${nn(rows.length, "question")} below we have to answer No, because our P&Ps do not fully cover the requirement yet. Each one lists what our policies say today, grouped by the policy where the change would naturally go.\n\n${parts}\n\nCould you let me know who will update each policy, and by when?\n\nThank you,\nAlex` : "No “No” answers to include. Approve some questions first, or choose “Every No answer”.";
}

// ------------------------------------------------------------ email draft
let MAIL_FOR = "guide";
function openMail(kind) {
  MAIL_FOR = kind === "questionnaire" ? "questionnaire" : "guide";
  $("#mail-which").innerHTML = MAIL_FOR === "guide"
    ? `<option value="reviewed">Gaps you accepted or changed</option><option value="shown">Every gap shown now</option>`
    : `<option value="reviewed">No answers you approved</option><option value="all">Every No answer</option>`;
  $("#mail-which").value = MAIL_FOR === "guide" ? (S.results.reviewed ? "reviewed" : "shown") : (Q.v.counts.approved ? "reviewed" : "all");
  buildMail(); $("#mail-copied").textContent = ""; $("#dlg-email").showModal();
}
function buildMail() {
  if (MAIL_FOR === "questionnaire") return buildQMail();
  const which = $("#mail-which").value;
  const rows = (which === "reviewed" ? S.results.rows.filter((r) => r.decision) : shownRows()).filter((r) => r.verdict !== "covered");
  const title = S.results.guide.title;
  const byPol = {};
  rows.forEach((r) => { const k = r.home[0] || "Policy to be decided"; (byPol[k] = byPol[k] || []).push(r); });
  let n = 0;
  const parts = Object.keys(byPol).sort().map((p) => `${p}\n` + byPol[p].map((r) => {
    n += 1;
    return `${n}. [${VNAME[r.verdict]}, ${TNAME[r.tier].toLowerCase()}] ${r.question}\n   Guide: ${r.guide}\n   Finding: ${r.explanation}${r.decision?.note ? `\n   My note: ${r.decision.note}` : ""}`;
  }).join("\n\n")).join("\n\n");
  $("#mail-subject").value = `${title}: ${rows.length} requirement${rows.length === 1 ? "" : "s"} not fully met in our P&Ps`;
  $("#mail-body").value = rows.length ? `Hi,\n\nI checked our P&Ps against the ${title}. The requirements below are not fully met. Each one lists the Guide section, what our policies say today, and the policy where the change would naturally go.\n\n${parts}\n\nCould you let me know who will update each policy, and by when?\n\nThank you,\nAlex` : "No gaps to include. Accept or change some verdicts first, or choose “Every gap shown now”.";
}

// ------------------------------------------------------------ jobs
function watchJob(job, onDone) {
  S.job = job;
  const bar = $("#jobbar");
  bar.hidden = false; bar.classList.remove("failed");
  const tick = async () => {
    let j;
    try {
      const r = await fetch(`/api/jobs/${job.id}`);
      // jobs live in the server's memory: after a restart (a deploy) it no longer knows this one
      if (r.status === 404) j = { ...job, status: "failed", lost: true, message: "", error: "" };
      else if (!r.ok) throw new Error(String(r.status));
      else j = await r.json();
    } catch { setTimeout(tick, 4000); return; }   // the site is restarting or offline for a moment: keep asking
    const pct = j.total ? Math.round((100 * j.done) / j.total) : (j.status === "done" ? 100 : 5);
    const what = h(lowerFirst(j.label));
    bar.innerHTML = `<div class="row" style="align-items:center"><span class="jobface"></span><b>${j.status === "running" ? `Reed is ${what}` : j.status === "failed" ? `Reed couldn't finish ${what}` : `Reed finished ${what}`}</b><span class="muted">${h(j.message || "")}</span>
      <span style="margin-left:auto">${j.total ? `${j.done} of ${j.total}` : ""}${j.spent ? ` · spent ${usd(j.spent)}` : ""}</span>
      ${j.status !== "running" ? `<button class="ghost" id="job-close">Close</button>` : ""}</div><div class="bar"><i style="width:${pct}%"></i></div>
      ${j.error ? `<div class="err">${h(j.error)}</div>` : ""}`;
    $("#job-close")?.addEventListener("click", () => (bar.hidden = true));
    if (j.status === "running") {
      const first = !REED.busy || REED.job !== j.id;
      REED.busy = true; REED.job = j.id;
      reedSay(`I'm ${what}…${j.message ? `<span class="small">${h(j.message)}</span>` : ""}${j.total ? `<span class="small">${j.done} of ${j.total}${j.spent ? ` · ${usd(j.spent)} so far` : ""}</span>` : ""}`, "thinking", first);
      setTimeout(tick, 1500);
      return;
    }
    if (j.status === "failed") {
      bar.classList.add("failed");
      REED.busy = false; REED.until = Date.now() + 15000;
      if (j.lost) {
        const why = `The site restarted while I was ${what} (usually because an update was deployed), so I stopped. Everything I finished before the restart is kept.${job.kind === "answer" ? " Press <b>Answer</b> again to do the rest: questions that already have an answer are skipped, so they are not paid for twice." : " Start it again to finish."}`;
        bar.querySelector("b").textContent = `Reed's run was stopped by a site restart`;
        bar.insertAdjacentHTML("beforeend", `<div class="err">${why}</div>`);
        reedSay(why, "concern");
        try { if (onDone) await onDone(j); } catch { /* the page refreshes what was kept; nothing more to do */ }
      } else reedSay(`Something went wrong while ${what}.${j.error ? `<span class="small">${h(j.error)}</span>` : ""}`, "concern");
      setTimeout(reedBack, 15100);
      return;
    }
    try { if (onDone) await onDone(j); } finally {
      REED.busy = false; REED.until = Date.now() + 7000;
      reedSay(`Done ${what}.${j.spent ? ` That cost ${usd(j.spent)}.` : ""}`, "happy");
      setTimeout(reedBack, 7100);
    }
    setTimeout(() => { if (S.job?.id === j.id && j.status === "done") bar.hidden = true; }, 6000);
  };
  tick();
}
async function resumeJobs() {
  const js = await fetch("/api/jobs").then((r) => r.json());
  const run = js.find((j) => j.status === "running");
  if (!run) return;
  if (run.kind === "answer" || run.kind === "upload") watchJob(run, async (j) => { await loadQuestionnaires(j.result?.questionnaire || j.questionnaire || Q.id); });
  else if (run.kind === "policy-preview") watchJob(run, async (j) => { showTab("policies"); showPreview(j.result); });
  else if (run.kind === "policy") watchJob(run, afterPolicyJob(run.policy));
  else watchJob(run, async () => { await loadGuides(run.result?.guide || S.gid); });
}

// ------------------------------------------------------------ from a clause to its full P&P, and back
// Any clause Reed read can be opened in the Policies tab, marked where it sits in the full P&P.
// The way back is kept until Alex uses it or leaves the Policies tab by hand.
let RETURN = null;   // { tab, sel, what, label, y, clause }
const gotoBtn = (id) => id ? `<button type="button" class="link goto" data-goto="${h(id)}" title="Show this clause in the full P&amp;P, in the Policies tab">Open in full P&amp;P</button>` : "";
function onGoto(root, from) {
  $(root).addEventListener("click", (e) => {
    const b = e.target.closest("[data-goto]"), card = b?.closest(".card");
    if (!b || !card) return;
    e.preventDefault(); e.stopPropagation();   // the button sits inside a clause's tick box label
    gotoClause(b.dataset.goto, from(card));
  });
}
function setReturn(r) {
  RETURN = r;
  const el = $("#pol-return");
  el.hidden = !r;
  el.innerHTML = r ? `<button data-return>← ${h(r.label)}</button><span class="small">You came here from <b>${h(r.what)}</b> to read <b>${h(r.clause)}</b>. Going back keeps your place and your ticks.</span>` : "";
}
async function gotoClause(id, from) {
  const pid = id.split(":")[0];
  if (!P.list) await loadPolicies();
  if (!P.list.policies.some((p) => p.policy === pid)) return alert(`${pid} is no longer in the P&P library (it was retired), so there is no full P&P to open.`);
  setReturn({ ...from, y: window.scrollY, clause: id });
  showTab("policies");
  await openPolicy(pid, id);
}
function showClause(pid, id) {
  // the exact clause; else its parts (a heading such as III.B is split into III.B.1, III.B.2 …); else the nearest heading above it
  const all = $$("#pol-detail [data-cid]"), lc = id.toLowerCase();
  let hits = all.filter((x) => x.dataset.cid.toLowerCase() === lc), how = "";
  if (!hits.length) { hits = all.filter((x) => x.dataset.cid.startsWith(id + ".")); how = hits.length ? "parts" : ""; }
  for (let up = id; !hits.length && up.lastIndexOf(".") > up.indexOf(":");) {
    up = up.slice(0, up.lastIndexOf("."));
    hits = all.filter((x) => x.dataset.cid === up); how = hits.length ? "above" : "";
  }
  if (!hits.length) {
    $("#pol-detail").insertAdjacentHTML("afterbegin", `<div class="note warn small"><b>${h(id)}</b> is not in ${h(pid)} as it reads now. It may have been renumbered or taken out when the P&amp;P was replaced; the clauses below are the current ones.</div>`);
    return reedTab("policies", `I couldn't find <b>${h(id)}</b> in ${h(pid)} as it reads now. It may have been renumbered when the P&amp;P was replaced.`, "concern");
  }
  hits.forEach((x) => { x.closest("details").open = true; x.classList.add("hit"); });
  hits[0].scrollIntoView({ block: "center" });
  const where = how === "parts" ? `${h(id)} is split into ${nn(hits.length, "part")} here; they are marked`
    : how === "above" ? `${h(id)} is not split out on its own here, so I marked the heading it sits under, ${h(hits[0].dataset.cid)}` : `Here is <b>${h(id)}</b>, marked`;
  reedTab("policies", `${where}, with the rest of ${h(pid)} around it.${RETURN ? ` “${h(RETURN.label)}” at the top takes you back to ${h(RETURN.what)}.` : ""}`);
}
function goBack() {
  const r = RETURN;
  setReturn(null);
  if (!r) return;
  showTab(r.tab);
  window.scrollTo(0, r.y);
  const card = $(r.sel);
  if (!card) return;
  const box = card.getBoundingClientRect();
  if (box.bottom < 80 || box.top > window.innerHeight) card.scrollIntoView({ block: "start" });
  card.classList.remove("back-here"); void card.offsetWidth; card.classList.add("back-here");
}

// ------------------------------------------------------------ policies
const P = { list: null, filter: { q: "", folder: "" }, open: null, view: null, preview: null };
const PACT = { added: "added", replaced: "replaced", retired: "retired" };
const SECT = { POLICY: "II. Policy", PROCEDURE: "III. Procedure" };

async function loadPolicies(open) {
  P.list = await api("/api/policies");
  const c = P.list.counts;
  $("#pol-info").textContent = `${c.policies} P&Ps · ${c.clauses.toLocaleString()} clauses · ${c.folders} folders · search index built ${P.list.index_built || "?"}`
    + (P.list.index_waiting?.pending ? ` · ${nn(P.list.index_waiting.pending, "change", "changes")} waiting to reach the vector database${P.list.index_waiting.error ? " (Reed is retrying)" : ""}` : "");
  reedTab("policies", `These are the ${c.policies} Medi-Cal P&amp;Ps I search, ${c.clauses.toLocaleString()} clauses in all. When one is revised, upload the new PDF and I'll show you what changed before anything is saved.`);
  renderPolChanges();
  if (open !== undefined) P.open = open;
  if (P.open && P.list.policies.some((p) => p.policy === P.open)) await openPolicy(P.open);
  else { P.open = null; renderPolList(); }
}
function revDates(a, b, bold) {
  if (a && b && a === b) return `revised date unchanged, ${h(a)}`;
  return `revised ${h(a || "?")} → ${bold ? "<b>" : ""}${h(b || "?")}${bold ? "</b>" : ""}`;
}
function changeLine(c) {
  const k = c.clauses || {};
  const parts = c.action === "retired" ? [`${nn(k.removed || 0, "clause")} taken out of the search`]
    : c.action === "added" ? [`${nn(k.added || 0, "clause")} added to the search`]
    : [k.changed && `${nn(k.changed, "clause")} reworded`, k.added && `${k.added} added`, k.removed && `${k.removed} removed`].filter(Boolean);
  const dates = c.action === "replaced" ? ` (${revDates(c.old?.revised, c.new?.revised)})` : "";
  return `${h(c.at)} · <b>${h(c.policy)}</b> ${PACT[c.action] || h(c.action)}${dates} · ${parts.join(", ") || "no clause changed"}${c.affected ? ` · ${nn(c.affected, "answer or check", "answers and checks")} marked` : ""}`;
}
function renderPolChanges() {
  const ch = P.list.changes;
  $("#pol-changes").innerHTML = ch.length ? `<div class="note"><b>Recent changes</b>
    <ul class="tight">${ch.slice(0, 5).map((c) => `<li><button class="link" data-pol="${h(c.policy)}">${changeLine(c)}</button>${c.note ? ` <span class="muted small">· ${h(c.note)}</span>` : ""}</li>`).join("")}</ul>
    ${ch.length > 5 ? `<span class="muted small">and ${ch.length - 5} earlier, in your journal</span>` : ""}</div>` : "";
  $$("#pol-changes [data-pol]").forEach((b) => b.onclick = () => openPolicy(b.dataset.pol));
}
function renderPolList() {
  $("#pol-detail").hidden = true; $("#pol-list").hidden = false;
  const f = P.filter, q = f.q.toLowerCase();
  const folders = [...new Set(P.list.policies.map((p) => p.folder))].sort();
  const rows = P.list.policies.filter((p) => (!f.folder || p.folder === f.folder)
    && (!q || `${p.policy} ${p.title} ${p.department || ""}`.toLowerCase().includes(q)));
  $("#pol-list").innerHTML = `<div class="toolbar">
      <input type="search" id="pol-q" placeholder="Search number, title or department" value="${h(f.q)}">
      <select id="pol-folder"><option value="">All folders</option>${folders.map((x) => `<option ${x === f.folder ? "selected" : ""}>${h(x)}</option>`).join("")}</select>
      <span class="muted small">${nn(rows.length, "P&P")} shown</span>
    </div>
    <table class="pol-table"><thead><tr><th>Policy</th><th>Title</th><th>Department</th><th>Revised</th><th>Pages</th><th>Clauses</th><th>Last change here</th></tr></thead><tbody>
    ${rows.map((p) => `<tr data-pol="${h(p.policy)}"><td><b>${h(p.policy)}</b></td><td>${h(p.title)}</td><td class="small">${h(p.department || "")}</td>
      <td style="white-space:nowrap">${h(p.revised || "")}</td><td>${p.pages ?? ""}</td><td>${p.clauses}</td>
      <td class="small">${p.change ? `${PACT[p.change.action] || h(p.change.action)} ${h(p.change.at.slice(0, 10))}` : ""}</td></tr>`).join("")}
    </tbody></table>`;
  const qi = $("#pol-q");
  qi.oninput = (e) => { f.q = e.target.value; const pos = e.target.selectionStart; renderPolList(); $("#pol-q").focus(); $("#pol-q").setSelectionRange(pos, pos); };
  $("#pol-folder").onchange = (e) => { f.folder = e.target.value; renderPolList(); };
  $$("#pol-list tr[data-pol]").forEach((tr) => tr.onclick = () => openPolicy(tr.dataset.pol));
}
function usesHtml(u, verb) {
  if (!u.count) return `<p class="muted small">No questionnaire answer or Guide check has read this P&amp;P yet.</p>`;
  const ql = u.questionnaires.map((q) => `<li>${h(q.title)}: ${nn(q.items.length, "answer")} (${q.items.map((i) => `Q${i.n}${i.cited ? "*" : ""}`).join(", ")})</li>`);
  const gl = u.guides.map((g) => `<li>${h(g.title)}: ${nn(g.items.length, "check")} (${g.items.map((i) => `${h(i.id)}${i.cited ? "*" : ""}`).join(", ")})</li>`);
  return `<p class="small">${nn(u.count, "answer or Guide check", "answers and Guide checks")} read this P&amp;P${verb ? `. ${verb}` : ""}</p>
    <ul class="tight small">${ql.join("")}${gl.join("")}</ul><p class="muted small">* cited it as evidence.</p>`;
}
// a table as the PDF lays it out; each group of rows the search holds as one piece is its own <tbody>, so a link to that piece can mark it
function gridHtml(t) {
  const owner = {};
  t.pieces.forEach((x) => x.rows.forEach((i) => (owner[i] = x.id)));
  const cols = Math.max(t.header.length, ...t.rows.map((r) => r.length));
  const cells = (r, tag) => Array.from({ length: cols }, (_, k) => `<${tag}>${h(r[k] || "")}</${tag}>`).join("");
  const groups = [];
  t.rows.forEach((r, i) => {
    const id = owner[i] || "", g = groups[groups.length - 1];
    if (g && g.id === id) g.rows.push(r); else groups.push({ id, rows: [r] });
  });
  const under = t.label.replace(/\.?¶\d+\(table\)$/, "");
  return `<div class="clause tbl"><span class="pg"><b>Table under ${h(under)}</b> · p. ${t.page} · ${nn(t.rows.length, "row")}${t.pieces.length > 1 ? ` · searched as ${t.pieces.length} pieces, split by the darker lines` : ""}</span>
    <div class="tbl-wrap"><table class="grid">${t.header.length ? `<thead><tr>${cells(t.header, "th")}</tr></thead>` : ""}
    ${groups.map((g) => `<tbody${g.id ? ` data-cid="${h(g.id)}" title="${h(g.id.slice(g.id.indexOf(":") + 1))}"` : ""}>${g.rows.map((r) => `<tr>${cells(r, "td")}</tr>`).join("")}</tbody>`).join("")}</table></div></div>`;
}
async function openPolicy(pid, focus) {
  P.open = pid;
  $("#pol-list").hidden = true;
  const el = $("#pol-detail"); el.hidden = false;
  el.innerHTML = `<p class="muted">Loading ${h(pid)}…</p>`;
  const v = P.view = await api(`/api/policies/${encodeURIComponent(pid)}`);
  const p = v.policy;
  const bySec = {};
  v.clauses.forEach((c) => (bySec[c.section] = bySec[c.section] || []).push(c));
  const grid = {}, drawn = new Set();
  (v.tables || []).forEach((t) => t.pieces.forEach((x) => (grid[x.id] = t)));
  const clauseHtml = (c) => {
    const t = grid[c.id];
    if (t) { if (drawn.has(t)) return ""; drawn.add(t); return gridHtml(t); }
    return `<div class="clause" data-cid="${h(c.id)}"><span class="pg"><b>${h(c.label)}</b> · ${pages(c.pages)} · ${c.words} words${c.kind === "table" ? " · table row" : ""}</span><div>${h(c.text)}</div></div>`;
  };
  el.innerHTML = `<p><button class="link" id="pol-back">← All P&amp;Ps</button></p>
    <div class="card">
      <div class="head"><b>${h(p.policy)}</b><span>${h(p.department || "")}${p.section ? ` · ${h(p.section)}` : ""}</span>
        <span>applies to ${h((p.applies || []).join(", "))}</span>
        <span style="margin-left:auto;display:flex;gap:8px">
          ${v.has_pdf ? `<a href="/api/policies/${encodeURIComponent(pid)}/pdf" target="_blank" rel="noopener"><button class="ghost" type="button">Open the PDF</button></a>` : ""}
          <button class="ghost" id="pol-replace">Replace with a new version</button>
          <button class="danger" id="pol-retire">Retire</button></span></div>
      <div class="q">${h(p.title)}</div>
      <p class="small">Effective ${h(p.effective || "?")} · revised <b>${h(p.revised || "?")}</b>${p.ceo_approval ? ` · CEO approval ${h(p.ceo_approval)}` : ""} · ${nn(p.pages || 0, "page")} · file ${h(p.file || "")}</p>
      ${p.purpose ? `<p><span class="muted">Purpose:</span> ${h(p.purpose)}</p>` : ""}
      ${v.warnings.length ? `<div class="note warn small">When it was split: ${v.warnings.map(h).join("; ")}</div>` : ""}
      ${(p.policies_cited || []).length || (p.apls_cited || []).length ? `<p class="small muted">Refers to ${[...(p.policies_cited || []).map((x) => `<button class="link" data-pol="${h(x)}">${h(x)}</button>`), ...(p.apls_cited || []).map((x) => `APL ${h(x)}`)].join(", ")}</p>` : ""}
    </div>
    <details class="part" open><summary><b>Used by</b></summary><div class="part-body">${usesHtml(v.uses, "If this P&P is replaced, they are marked so you can run them again.")}</div></details>
    ${v.changes.length ? `<details class="part" open><summary><b>Changes made here</b> (${v.changes.length})</summary><div class="part-body"><ul class="tight">${v.changes.map((c) => `<li class="small">${changeLine(c)}${c.note ? `<br><span class="muted">Note: ${h(c.note)}</span>` : ""}</li>`).join("")}</ul></div></details>` : ""}
    ${Object.keys(bySec).map((s) => `<details class="part" ${Object.keys(bySec).length === 1 ? "open" : ""}><summary><b>${h(SECT[s] || s)}</b> · ${nn(bySec[s].length, "clause")} in the search</summary><div class="part-body">
      ${bySec[s].map(clauseHtml).join("")}</div></details>`).join("")}
    ${v.definitions.length ? `<details class="part"><summary><b>Glossary</b> · ${nn(v.definitions.length, "term")}</summary><div class="part-body">${v.definitions.map((d) => `<div class="clause" data-cid="${h(`${pid}:def:${d.term}`)}"><b>${h(d.term)}</b>: ${h(d.definition)}</div>`).join("")}</div></details>` : ""}`;
  $("#pol-back").onclick = () => { P.open = null; renderPolList(); window.scrollTo(0, 0); };
  $$("#pol-detail [data-pol]").forEach((b) => b.onclick = () => P.list.policies.some((x) => x.policy === b.dataset.pol) ? openPolicy(b.dataset.pol) : alert(`${b.dataset.pol} is not in the Medi-Cal library.`));
  $("#pol-replace").onclick = pUpload;
  $("#pol-retire").onclick = () => pRetire(v);
  window.scrollTo(0, 0);
  if (focus) showClause(pid, focus);
}

// word-level comparison of a reworded clause: removed words struck through, new words underlined
function wordDiff(a, b) {
  const A = a.split(/\s+/).filter(Boolean), B = b.split(/\s+/).filter(Boolean), n = A.length, m = B.length;
  if (n * m > 2e6) return `<div><del>${h(a)}</del></div><div><ins>${h(b)}</ins></div>`;
  const L = new Uint16Array((n + 1) * (m + 1)), W = m + 1;
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--)
    L[i * W + j] = A[i] === B[j] ? L[(i + 1) * W + j + 1] + 1 : Math.max(L[(i + 1) * W + j], L[i * W + j + 1]);
  const out = []; let i = 0, j = 0;
  const push = (t, w) => { const last = out[out.length - 1]; if (last && last[0] === t) last[1].push(w); else out.push([t, [w]]); };
  while (i < n && j < m) {
    if (A[i] === B[j]) { push("=", A[i]); i++; j++; }
    else if (L[(i + 1) * W + j] >= L[i * W + j + 1]) push("-", A[i++]);
    else push("+", B[j++]);
  }
  while (i < n) push("-", A[i++]);
  while (j < m) push("+", B[j++]);
  return out.map(([t, ws]) => t === "=" ? h(ws.join(" ")) : t === "-" ? `<del>${h(ws.join(" "))}</del>` : `<ins>${h(ws.join(" "))}</ins>`).join(" ");
}
function previewHtml(r) {
  const d = r.diff, cur = r.current;
  const head = r.action === "replace"
    ? `<h3>Replace ${h(r.policy)}?</h3><table class="small"><thead><tr><th></th><th>In the library now</th><th>This PDF</th></tr></thead><tbody>
        <tr><td>Title</td><td>${h(cur.title)}</td><td>${h(r.title)}</td></tr>
        <tr><td>Revised</td><td>${h(cur.revised || "?")}</td><td><b>${h(r.revised || "?")}</b></td></tr>
        <tr><td>File</td><td>${h(cur.file || "")}</td><td>${h(r.file || "")}</td></tr>
        <tr><td>Clauses</td><td>${cur.clauses}</td><td>${r.clauses}</td></tr></tbody></table>`
    : `<h3>Add ${h(r.policy)}?</h3><p><b>${h(r.title)}</b><br><span class="small">Revised ${h(r.revised || "?")} · ${nn(r.pages || 0, "page")} · applies to ${h((r.applies || []).join(", "))} · ${nn(r.clauses, "clause")} and ${nn(r.definitions, "glossary term")} will be searched.</span></p>
       <p class="muted small">This number is not in the library yet, so nothing that exists is changed.</p>`;
  const warn = [
    r.older && `This PDF is <b>older</b> (revised ${h(r.revised)}) than the version in the library (revised ${h(cur.revised)}). Check you picked the right file.`,
    !r.identical && cur && cur.revised && r.revised === cur.revised && `The wording changed but the revised date (${h(r.revised)}) is the same as the version in the library. Usually a new version has a new date; check you picked the right file.`,
    r.identical && `Every clause reads the same as the version in the library. Saving it only updates the dates and file name; nothing is marked.`,
    r.warnings.length && `When it was split: ${r.warnings.map((w) => h(w.replace(/\.$/, ""))).join("; ")}.`,
  ].filter(Boolean).map((w) => `<div class="note warn small">${w}</div>`).join("");
  let body = "";
  if (d && !r.identical) {
    const sec = (title, list, fn) => list.length ? `<details class="part" open><summary><b>${title}</b> (${list.length})</summary><div class="part-body">${list.map(fn).join("")}</div></details>` : "";
    body = `<p class="small">Compared clause by clause: <b>${nn(d.changed.length, "reworded")}</b>, <b>${d.added.length} added</b>, <b>${d.removed.length} removed</b>, ${d.same} the same.</p>
      ${sec("Reworded", d.changed, (c) => `<div class="clause"><span class="pg"><b>${h(c.label)}</b> · ${pages(c.pages)} · <del>removed</del> <ins>added</ins></span><div>${wordDiff(c.old, c.text)}</div></div>`)}
      ${sec("Added", d.added, (c) => `<div class="clause"><span class="pg"><b>${h(c.label)}</b> · ${pages(c.pages)}</span><div><ins>${h(c.text)}</ins></div></div>`)}
      ${sec("Removed", d.removed, (c) => `<div class="clause"><span class="pg"><b>${h(c.label)}</b></span><div><del>${h(c.text)}</del></div></div>`)}`;
  }
  const marks = r.action === "replace" && !r.identical ? usesHtml(r.uses, "When you save, each is marked “P&P changed” so you can answer or check it again. Nothing is re-run or billed until you choose.") : "";
  return head + warn + body + marks + `<p class="muted small">Saving rebuilds the search with the new clauses (about a minute). Questions and checks keep working meanwhile; the switch happens at the end.</p>`;
}
async function pUpload() {
  if (!(await needUnlock())) return;
  $("#pu-file").value = "";
  $("#dlg-pupload").showModal();
}
function showPreview(r) {
  P.preview = r;
  $("#pp-body").innerHTML = previewHtml(r);
  $("#pp-note").value = "";
  $("#pp-go").textContent = r.action === "replace" ? (r.identical ? "Save anyway" : `Replace ${r.policy}`) : `Add ${r.policy}`;
  $("#dlg-ppreview").showModal();
}
function afterPolicyJob(pid) {
  return async () => { await Promise.all([loadPolicies(pid), loadQuestionnaires(Q.id), loadGuides(S.gid)]); };
}
async function pRetire(v) {
  if (!(await needUnlock())) return;
  $("#rt-title").textContent = `Retire ${v.policy.policy}?`;
  $("#rt-body").innerHTML = `<p>${h(v.policy.title)}</p><p class="small">Its ${nn(v.clauses.length, "clause")} are taken out of the search, so no answer or check will cite it again. It is a record in your journal and the change list; to bring it back, upload its PDF again.</p>
    ${usesHtml(v.uses, "They are marked “P&P changed” so you can run them again.")}`;
  $("#rt-note").value = "";
  $("#dlg-retire").showModal();
}

// ------------------------------------------------------------ profile
async function loadJournal() {
  const J = await api("/api/journal");
  reedTab("profile", J.length ? `This is your record: ${nn(J.length, "decision")}, newest first, each with the time. It's the audit trail for everything you approved or changed.` : "Nothing here yet. When you approve an answer or accept a gap, I note it here with the time.");
  const qs = J.some((j) => j.tab === "questionnaire") ? await api("/api/questionnaires").catch(() => []) : [];
  const qtitle = (id) => (qs.find((q) => q.id === id) || {}).title || id;
  const cites = (j) => j.tab === "questionnaire" && j.action !== "undo" && j.citations
    ? `<br><span class="small muted">${j.citations.length ? nn(j.citations.length, "citation") : "no citation"}${j.citations_changed?.length ? `, ${j.citations_changed.length} different from Reed's` : ", as Reed cited"}</span>` : "";
  const what = (j) => (j.tab === "questionnaire"
    ? { accept: `approved <b>${VNAME[j.verdict] || ""}</b> (${j.verdict === "covered" ? "Yes" : "No"})`, change: `changed <b>${VNAME[j.model_verdict] || ""}</b> → <b>${VNAME[j.verdict] || ""}</b> (${j.verdict === "covered" ? "Yes" : "No"})`, undo: "undid an approval", "add question": "added a question" }
    : { accept: `accepted <b>${VNAME[j.verdict] || ""}</b>`, change: `changed <b>${VNAME[j.model_verdict] || ""}</b> → <b>${VNAME[j.verdict] || ""}</b>`, undo: "undid a decision", "edit rule": `edited the rule (${Object.keys(j.changed || {}).join(", ") || "no change"})`, "add rule": "added a rule", "delete rule": "deleted a rule" })[j.action] || h(j.action);
  const polWhat = (j) => {
    const k = j.clauses || {};
    const cl = [k.changed && `${k.changed} reworded`, k.added && `${k.added} added`, k.removed && `${k.removed} removed`].filter(Boolean).join(", ") || "no clause changed";
    const marked = j.affected ? `<br><span class="small muted">${nn(j.affected, "answer or check", "answers and checks")} marked to run again</span>` : "";
    return (j.action === "replaced" ? `replaced the P&amp;P (${revDates(j.old_revised, j.revised, true)})`
      : j.action === "added" ? `added the P&amp;P (revised ${h(j.revised || "?")})` : `retired the P&amp;P`) + `<br><span class="small muted">clauses: ${cl}</span>` + marked;
  };
  const where = (j) => j.tab === "guide" ? `Guide updates<br><span class="muted small">${h(j.guide)}</span>`
    : j.tab === "questionnaire" ? `Questionnaire<br><span class="muted small">${h(qtitle(j.questionnaire))}</span>`
    : j.tab === "policies" ? "Policies" : h(j.tab);
  $("#journal").innerHTML = J.length ? `<table class="journal"><thead><tr><th>When</th><th>Where</th><th>Item</th><th>What you did</th><th>Note</th></tr></thead><tbody>
    ${J.map((j) => `<tr><td style="white-space:nowrap">${h(j.t)}</td><td>${where(j)}</td><td><b>${h(j.item)}</b><br><span class="small">${h(j.question || "")}</span></td><td>${j.tab === "policies" ? polWhat(j) : what(j)}${cites(j)}</td><td>${h(j.note || "")}</td></tr>`).join("")}
  </tbody></table>` : `<p class="muted">Nothing yet. Your approvals on the questionnaire, your decisions on the Guide gaps and the P&amp;Ps you add, replace or retire show up here.</p>`;
}

// ------------------------------------------------------------ wiring
$$(".tabs button").forEach((b) => (b.onclick = () => { if (b.dataset.tab !== "policies") setReturn(null); showTab(b.dataset.tab); }));
onGoto("#tab-questionnaire", (c) => ({ tab: "questionnaire", sel: `#q-cards .card[data-n="${c.dataset.n}"]`, what: `Q${c.dataset.n}`, label: "Back to questionnaire" }));
onGoto("#tab-guide", (c) => ({ tab: "guide", sel: `#gap-cards .card[data-id="${CSS.escape(c.dataset.id)}"]`, what: c.dataset.id, label: "Back to Guide check" }));
$("#pol-return").addEventListener("click", (e) => { if (e.target.closest("[data-return]")) goBack(); });
$$("#steps li").forEach((li) => (li.onclick = () => showStep(li.dataset.step)));
$("#guide-pick").onchange = (e) => { S.gid = e.target.value; guideChanged(); };
$("#lock").onclick = async () => { if (passcode()) { if (confirm("Lock again? Paid runs and saving will ask for the passcode.")) { sessionStorage.removeItem("readily-pass"); setLock(); } } else await askPasscode(); };
$("#btn-upload").onclick = async () => { if (await needUnlock()) $("#dlg-upload").showModal(); };
$("#dlg-upload").addEventListener("close", async () => {
  if ($("#dlg-upload").returnValue !== "ok") return;
  const fd = new FormData();
  fd.append("file", $("#up-file").files[0]); fd.append("title", $("#up-title").value); fd.append("program", $("#up-program").value);
  const job = await api("/api/guides", { body: fd });
  watchJob(job, async (j) => { await loadGuides(j.result?.guide); showStep("choose"); });
});
$("#dlg-rule").addEventListener("close", () => { if ($("#dlg-rule").returnValue === "ok") saveRule(); });
$("#q-pick").onchange = (e) => { Q.id = e.target.value; Q.filter = { show: "all", q: "" }; qChanged(); };
$("#btn-qupload").onclick = async () => { if (await needUnlock()) $("#dlg-qupload").showModal(); };
$("#dlg-qupload").addEventListener("close", async () => {
  if ($("#dlg-qupload").returnValue !== "ok") return;
  const fd = new FormData();
  fd.append("file", $("#qu-file").files[0]); fd.append("title", $("#qu-title").value);
  if ($("#qu-apl").files[0]) fd.append("apl", $("#qu-apl").files[0]);
  const job = await api("/api/questionnaires", { body: fd });
  watchJob(job, async (j) => { await loadQuestionnaires(j.result?.questionnaire); });
});
$("#dlg-header").addEventListener("close", async () => {
  if ($("#dlg-header").returnValue !== "ok") return;
  if (!(await needUnlock())) return;
  Q.v.meta = await api(`/api/questionnaires/${Q.id}/header`, { method: "PUT", body: { plan_name: $("#hd-plan").value, county: $("#hd-county").value } });
  renderQHead();
});
$("#btn-pupload").onclick = pUpload;
$("#dlg-pupload").addEventListener("close", async () => {
  if ($("#dlg-pupload").returnValue !== "ok" || !$("#pu-file").files[0]) return;
  const fd = new FormData();
  fd.append("file", $("#pu-file").files[0]);
  const job = await api("/api/policies/preview", { body: fd });
  watchJob(job, async (j) => showPreview(j.result));
});
$("#dlg-ppreview").addEventListener("close", async () => {
  const r = P.preview; P.preview = null;
  if (!r) return;
  if ($("#dlg-ppreview").returnValue !== "ok") { await api(`/api/policies/preview/${r.token}`, { method: "DELETE" }).catch(() => {}); return; }
  const job = await api("/api/policies/apply", { body: { token: r.token, note: $("#pp-note").value } });
  watchJob(job, afterPolicyJob(r.policy));
});
$("#dlg-retire").addEventListener("close", async () => {
  if ($("#dlg-retire").returnValue !== "ok") return;
  const pid = P.view.policy.policy;
  const job = await api(`/api/policies/${encodeURIComponent(pid)}/retire`, { body: { note: $("#rt-note").value } });
  watchJob(job, afterPolicyJob(null));
});
$("#mail-which").onchange = buildMail;
$("#mail-copy").onclick = async () => {
  await navigator.clipboard.writeText(`Subject: ${$("#mail-subject").value}\n\n${$("#mail-body").value}`);
  $("#mail-copied").textContent = "Copied";
};
$("#reed-stage").addEventListener("click", reedTip);
setLock();
Promise.all([loadQuestionnaires(), loadGuides()]).finally(resumeJobs);
