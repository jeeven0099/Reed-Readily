# Readily Module: platform design

Status: draft for agreement before building. Last updated 2026-12-11.

## 1. Who it is for and what it does

Alex is a compliance analyst at CalOptima Health, a Medi-Cal managed care plan. Alex's work never ends, because three things keep happening:

1. **DHCS publishes guidance**: a revised policy guide (such as the ECM Policy Guide), a new All Plan Letter (APL), or a regulatory questionnaire to answer.
2. **CalOptima revises its policies and procedures (P&Ps)**, often to close a gap Alex found.
3. **Alex reviews findings**: agrees, disagrees, adds notes, and tracks gaps until they are fixed.

The module supports two jobs on top of that:

- **Job 1, gap check:** turn a guidance document into individual requirements, check each one against the P&Ps, and keep a register of gaps with quotes and page numbers. The module **flags** gaps. It never edits a policy.
- **Job 2, questionnaire:** answer each question (for example, the 64 hospice questions from APL 25-008) with Yes/No, an explanation, and citations to the P&P text.

## 2. Design principles

| Principle | What it means in practice |
|---|---|
| **Everything is versioned** | Every guidance document and P&P is kept as dated versions. Nothing is overwritten, so any finding can be traced to the exact text it was based on. |
| **Only pay for what changed** | Search runs locally and is free. The model behind Reed is billed, so it only reads new or changed guidance, and only re-checks a requirement when its evidence has changed. The first run is the expensive one; later runs cost in proportion to the change. |
| **Evidence first** | Every verdict comes with exact quotes. Code checks that each quote really appears in the cited clause. Anything not supported by a quote is "not met", never assumed. |
| **Alex has the last word** | Every verdict can be reviewed and overridden. Reviews carry forward while the evidence stays the same. |
| **No surprise spend** | Every billed job shows a dry-run estimate first, and every call is logged with its cost. |
| **Alex's corrections become tests** | Overrides become labelled examples. Any change to a prompt, model or search setting must pass them before it is used. |

## 3. Scope

- **Now:** Medi-Cal P&Ps only (251 of 373). Only the ECM Policy Guide's sections marked "(Updated January 2026)". The hospice questionnaire.
- **Option for later:** a deeper sweep over the whole Guide and all 373 P&Ps. Same engine, larger job, with its own estimate.
- **Single user (Alex)** for now. Sign-in and roles are left for later.

## 4. How the pieces fit

```
 Alex uploads ─► Document library ─► Change detection ─► Requirement library ─┐
 (guidance,       (versions, dates,    (new/changed         (rules from guidance, │
  P&Ps,            hashes)              sections)             questionnaire items)  │
  questionnaires)        │                                                         ▼
                         └──► P&P clause index ──► Engine: search ─► verdict ─► Check results
                              (local, free)         (free)          (billed)        │
                                                                                     ▼
                                       Alex reviews ◄── Gap register / Questionnaire answers
                                            │                                        │
                                            └── overrides become test labels         └─► export
```

Work runs as **background jobs** with progress and cost shown, so Alex never waits on a single question.

## 5. Data model

SQLite to start: one file, easy to back up, enough for one analyst and thousands of requirements.

```
documents ──< document_versions ──< sections ──< requirements ──< checks ──< reviews
                     │                                               │
                     └──< clauses >────────── check_evidence ────────┘
jobs ──< llm_calls
```

| Table | Key fields | Notes |
|---|---|---|
| `documents` | id, kind (guidance / policy / questionnaire), code (e.g. GG.1354), title, issuer (DHCS / CalOptima), lines of business, programs (e.g. ECM, Hospice) | One row per document, whatever its version. |
| `document_versions` | id, document_id, version label, published / effective / revised dates, file path, sha256, uploaded_at, supersedes_id, status (current / superseded) | The same file uploaded twice is detected by its hash. |
| `sections` | id, version_id, path (e.g. VIII.auth), title, page_start, page_end, text, text_hash, update_marker (e.g. "Updated January 2026"), change (new / changed / unchanged / removed), prior_section_id | Guidance documents are split into sections. Changes are tracked at this level. |
| `clauses` | id, version_id, policy code, section label, page, text, context_text, embedding row | P&P chunks for search, as built today (7,676 clauses). Rebuilt one policy at a time when it is revised. |
| `requirements` | id, kind (rule / question), source (section_id or questionnaire item), text phrased as "Does the P&P state…?", elements, source sentences and pages, program, parts (question split), status (active / retired), extracted_by (model, prompt version), supersedes_id | Rules from guidance and questionnaire items share one table, because both go through the same check. |
| `checks` | id, requirement_id, search settings hash, verdict (covered / partial / conflict / not covered), per-element results, Yes/No answer, model, prompt version, cost, created_at, stale flag and reason | One row per billed verdict. Old checks are kept as history. |
| `check_evidence` | check_id, clause_id (with its version), rank, how it was found (search / neighbour / second look), quote used (if any), quote verified | Which clauses each verdict was shown. Makes "which verdicts relied on GG.1354?" a simple lookup when that policy is revised. |
| `reviews` | id, check_id, decision (agree / override), final verdict, note, gap status (open / in progress / fixed / accepted risk), owning policy, created_at | Alex's layer. Carried forward to a new check when its verdict and evidence are unchanged. Otherwise marked "re-review". |
| `jobs` | id, type, inputs, status, estimate, actual cost, progress, started, finished | Every run of extraction, checking, or answering. |
| `llm_calls` | job_id, step, model, input / output / cache tokens, cost, cache key | Spend ledger. Identical calls are answered from the saved response, at no cost. |

## 6. Workflows

### 6.1 New guidance (or a new version of it)

1. Alex uploads the PDF and sets its dates.
2. **Change detection** splits it into sections, then marks each section new, changed or unchanged:
   - if the document marks its updates (like this Guide's "Updated January 2026"), those markers are used;
   - if there is an earlier version, sections are matched by heading and text and compared;
   - with neither, every section counts as new.
3. **Date triage:** each changed section lists the P&Ps on the same programme last revised **before** that section's update date. Those cannot reflect the change, so they are reviewed first. For the ECM Guide, all four ECM P&Ps were revised in 2024, before January 2026.
4. **Extraction** (billed, estimate first): only new or changed sections go to Reed, which turns each into requirements. Rules from unchanged sections are kept as they are. Rules from changed sections are retired, and stay in history. Each rule is saved with its **elements** (the separate demands a reviewer checks one by one) and its **tier** from its strength: mandatory (must, must not, expected, right, change), recommended (should, may) or context (scope, exempt).
   - Two free code checks run on every rule: every Guide sentence in the section is cited by a rule or given a reason it carries none (`extract_rules.py`), and every number, unit and month in a rule appears in the sentences it cites, so "5 calendar days" for the Guide's "five working days" is flagged for Alex (`rule_checks.py`).
5. **Checking:** each new requirement runs through the engine (section 7), and the results go into the gap register. The checker judges the requirement's stored elements, the same list every time, so a re-check after a P&P change compares like with like.
6. **Gap list** (`gaps.py`): mandatory rules not covered are **gaps**; should/may rules not covered are listed separately as **recommended, not adopted**; scope and exempt rules as **context**. A P&P that skips a recommendation is not out of compliance, so recommendations never inflate the gap count.

### 6.2 A P&P is revised

1. Alex uploads the new version. Only that policy's clauses are re-split and re-embedded (free).
2. **Search runs again for every active requirement.** It's free and takes seconds per requirement.
3. **A verdict is redone only where the evidence changed**: the clauses shown differ from the last check, or one of them has new text. Everything else keeps its verdict.
4. Gaps tied to that policy that now come back "covered" are shown to Alex to confirm as fixed.

### 6.3 A questionnaire arrives

1. Alex uploads the questionnaire, and its questions are parsed.
2. Each question is split into its separate parts (Reed on Haiku 5.5, about $0.0001 per question). The split is saved.
3. Search, then the verdict step, give a Yes/No, an explanation and citations.
4. **Reuse:** a question seen before (same text) keeps its earlier answer if its evidence hasn't changed.
5. Alex reviews and edits, then exports the answers (Word or Excel, matching the questionnaire's layout).

### 6.4 Alex reviews

- One card per requirement shows: the requirement and its source page, the verdict, each element with its quote highlighted in the full clause, and every clause that was shown.
- Alex can agree, override, add notes, and set the gap status.
- **Filters:** open gaps, by policy, by programme, conflicts only, and checks needing re-review.

### 6.5 Changing the engine

Any change to a prompt, model or search setting must first pass:

- the labelled sets: 15 hospice, 12 ECM and 20 paraphrased search questions; 33 verdict items;
- every override Alex has made.

A new setting can be tried on those for a few cents before anything is re-checked. Re-checking existing results after an engine change is opt-in, with an estimate.

## 7. The engine (built and tested)

| Step | Current setting | Cost |
|---|---|---|
| P&P splitting | Clauses by section outline, with defined terms merged in (`readily/split_policies.py`) | Free |
| Search | bge-large-en-v1.5 (exact cosine) + BM25 keywords at 0.5 + policy match at 0.5, merged by reciprocal rank fusion; "the MCP" rewritten to "CalOptima Health" (`readily/search.py`) | Free |
| Programme preference | For ECM rules, the four ECM P&Ps (FF.4002, GG.1353, GG.1354, GG.1356) get 3 of every 4 result slots | Free |
| Neighbouring clauses | The clause before and after each of the top 8, if relevant enough | Free |
| Reranker | Tried (bge-reranker-large, v2-m3) and switched off: no gain over the hybrid ranking with neighbours, whole items and link | — |
| Question split | Reed on Haiku 5.5 splits each question once into parts (demand / detail / follows); the parts are stored and become the verdict's elements | About $0.0001 per question |
| Verdict | Reed on Sonnet 5.5 reads whole policy items (up to 400 words) and the matching Policy ↔ Procedure item: per-element met / conflict / not met with exact quotes, overall verdict; general clauses count but are flagged (`readily/verdict.py`). Judges the requirement's stored elements; an element left unanswered counts as not met | About $0.033 per requirement |
| Second look | If the policy points to another P&P for the detail ("in accordance with GG.1508"), search inside that policy and ask once more | Only when needed |

Measured on the 33 labelled verdict items, Sonnet 5.5 got 30 right (29 exact), gave no false "covered" verdicts and caught the labelled conflict, for $1.03. A lenient mode (up to three related quotes per element, code-checked relatedness) was tested on the same items: 29 right, no false "covered", $1.30. It is kept as an experiment and not used (EXPERIMENTS.md section 4.5). Its "stricter is judged by effect" rule was later moved into strict mode, after Q54 (a condition on providers that is stricter than the APL's) flipped from conflict to covered between two runs.

## 8. Cost model

| Activity | Unit cost (measured or estimated) | First run, current scope |
|---|---|---|
| Extract requirements from a guidance section | about $0.05 per section | 17 ECM sections: about $0.80 (47 Section VIII rules reused from the earlier run) |
| Check a requirement | about $0.035 (measured) | 70 ECM rules: about $2.45 (measured) |
| Answer a questionnaire question | about $0.033 including split (measured) | 64 hospice questions: about $2.20 (measured) |
| P&P revised | Search is free; checks only where evidence changed | Proportional to the change |

## 9. Screens

1. **Library:** documents and their versions, an upload button, dates, and what changed.
2. **Changes:** the new or changed sections of a guidance version, with the date triage list of P&Ps that predate them.
3. **Gap register:** the review cards from 6.4, with filters, export, and status tracking.
4. **Questionnaire:** questions with Yes/No and citations, editable, and an export button.
5. **Jobs and spend:** running jobs, estimates against actual costs, and total spend.

## 10. Deployment

- The search models need about 3–4 GB of memory and run slowly on a CPU. Most free hosting cannot run them.
- P&P clauses are embedded once, ahead of time. Only new requirements and revised policies need the models at run time.

**Options:**
- a small virtual machine with 8 GB of memory;
- a split setup, with the interface hosted and the engine on a worker machine.

To decide.

## 11. Open decisions

1. **Reranker model and question split:** waiting on the current test.
2. ~~General clauses~~ **Decided 2026-12-11:** a clause written for a broader group that clearly includes the one named (for example "any out-of-network Provider" for a hospice requirement) counts as met. It is flagged `general` and noted "hospice is not named", so Alex can still see it was not specific.
3. **Hosting** for the live URL (section 10).
4. **Interface framework:** for example, a FastAPI backend with a simple web front end, or a single-file app framework.

## 12. What exists today and what is left to build

| Exists (in `readily/`) | To build |
|---|---|
| P&P splitting and index; hybrid search (reranker tried, switched off); verdict step with quote check and second look; question split; questionnaire parser; ECM updated-section map (`ecm_updates.py`); the web app with review screens, export, policy library and journal behind a passcode; test sets, unit tests and CI; a Docker image deployed from CI to a Hugging Face Space, with saved work copied to a private dataset every 2 minutes and restored on start, and an optional keep-awake and uptime check | A database for saved work once several analysts work at once (the dataset copy suits one analyst: the last upload wins, and there are no per-record edits or queries) and the versioned document library; change detection for documents without markers; requirement extraction for the 17 remaining ECM sections; a job queue instead of one job at a time in the server process, and the spend ledger in the database; invalidation (6.2) |
