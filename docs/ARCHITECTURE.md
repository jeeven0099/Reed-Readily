# Architecture and functionality

This document describes how Reed Readily is built and what each part does. The [README](../README.md) is the step-by-step reference: commands, settings and file map. [EXPERIMENTS.md](EXPERIMENTS.md) shows the measurements behind each design choice.

---

## 1. What the system is for

**Alex** is a compliance analyst at CalOptima Health, a Medi-Cal managed care plan. Two tasks come up again and again in her work:

| Job | Input | What Alex gets |
|---|---|---|
| **Questionnaire** | A DHCS questionnaire. The default is the 64-question hospice questionnaire written from APL 25-008. | For each question: Yes/No, a verdict, word-for-word policy quotes with page numbers, and Reed's reasoning. Alex accepts or changes each answer, and the app fills in the form. |
| **Guide updates** | A DHCS policy guide. The default is the ECM Policy Guide, "Updated January 2026". | The guide's new rules, each checked against CalOptima's Policies and Procedures (P&Ps). Alex sees only the gaps and conflicts, conflicts first. |

Both jobs ask the same question: **does a CalOptima P&P state this requirement, and where?** So the system is one engine with two entry points. The engine finds the clauses, Reed judges them, and code checks Reed's work.

"Reed" is the assistant's name in the app. Reed runs on two models from Anthropic's API:
- **Sonnet 5.5** gives verdicts and extracts rules from the guide.
- **Haiku 5.5** splits each question into its parts.

Everything else runs locally and costs nothing: reading the PDFs, splitting them, embedding, searching, checking quotes and working out verdicts.

---

## 2. The big picture

```
                     ┌──────────────────────── OFFLINE (local, free, once per library change) ─────────────────────┐
  373 P&P PDFs ─────►│ split_policies.py ──► 251 Medi-Cal policies ──► 7,755 clause pieces + 2,331 definitions    │
                     │                                         │                                                   │
                     │                                         ▼                                                   │
                     │                    build_index.py ──► meaning index (bge-large, 1,024-d)                    │
                     │                                       keyword index (BM25)                                  │
                     │                                       policy-summary index                                  │
                     └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                                               │
          QUESTIONNAIRE JOB                                    │                 GUIDE-UPDATES JOB
  questionnaire PDF ─► parse_questionnaire.py                  │      guide PDF ─► guide_structure.py (sentence ids)
  APL PDF ──────────► apl.py (APL passage per question)        │                   guide_parts.py (which parts)
  split_query.py (Haiku) ─► parts with roles                   │                   extract_rules.py (Sonnet) ─► rules
                         │                                     │                   rule_checks.py (numbers match?)
                         └──────────────────┬──────────────────┘──────────────────────────┘
                                            ▼
                    search.py ─► top 8 + neighbours + whole items + Policy↔Procedure link   (local, free)
                                            ▼
                    verdict.py ─► Sonnet: one status per part, with quotes               (billed)
                                  code: every quote checked word for word, verdict worked out
                                            ▼
                    app/ (FastAPI + plain JavaScript): Questionnaire · Guide updates · Policies · Profile
                                            ▼
                    Alex reviews ─► form PDF / CSV, gap list CSV, manager email draft, decision journal
```

---

## 3. Components

| Layer | Files | Runs | Cost |
|---|---|---|---|
| Ingest | `split_policies.py`, `defined_terms.py` | locally, when a P&P is added or replaced | free |
| Index | `build_index.py`, `textnorm.py` | locally; only new clause texts are embedded | free |
| Questionnaire prep | `parse_questionnaire.py`, `apl.py`, `split_query.py` | once per questionnaire | Haiku: about $0.02 for 64 questions |
| Guide prep | `guide_structure.py`, `guide_parts.py`, `guide_register.py`, `extract_rules.py`, `rule_checks.py` | once per guide | Sonnet: about $0.05 per guide part |
| Search | `search.py` | every question or rule | free |
| Verdict | `verdict_prompt.py`, `prompts/verdict_system.md`, `verdict.py` | every question or rule | Sonnet: about $0.033 per question, $0.035 per rule |
| Model access | `llm.py` | every billed call | caches, ledger, estimates |
| App | `app/server.py`, `app/static/*.js`, `questionnaire_app.py`, `guide_update.py`, `gaps.py`, `policies_app.py` | the web server | free, except the billed actions it starts |
| Persistence | `persist.py` | live site only | free (private Hugging Face dataset) |
| Tests | `tests/`, `eval_search.py`, `eval_verdict.py` | CI and on demand | unit tests free; verdict test about $1.00 |

---

## 4. Ingest: from PDFs to clause pieces

CalOptima's P&Ps follow one template: a page-1 header with "Applicable to" boxes, then I. Purpose, II. Policy, III. Procedure, IV. Attachments, V. References, then approvals, revision history and a glossary. `split_policies.py` reads the PDF's text layer together with each word's position on the page. It handles each part as follows:

| Part of the P&P | What happens to it |
|---|---|
| Page-1 header | Becomes the **policy record**: number, title, department, dates, and the programs it applies to. The boxes are read by their drawn tick, not their label: the text layer lists every box, ticked or not. |
| "Applicable to" filter | Only policies with **Medi-Cal** ticked are kept: 251 of 373. Of the rest, 107 are OneCare or PACE only, 11 are administrative only, and 4 have no box ticked (the old Cal MediConnect). |
| I. Purpose | Stored on the policy record and used to find likely policies. **Never used as evidence**: "this policy describes ECM" proves nothing. |
| II. Policy and III. Procedure | **Split into clause pieces.** These are the evidence. |
| Tables | Read by their ruled lines. Each row is one clause. A row under 12 words is joined to the next row, and the column headings are repeated with each row. |
| References | A list of cited APLs and policies on the policy record. |
| Approvals, board actions | Dropped. |
| Glossary | Merged into `definitions.jsonl` (below). |

### How Policy and Procedure are cut

The splitter follows the policy's own outline (A. → 1. → a. → i.), using where each marker sits on the page:

| Rule | Why |
|---|---|
| A clause and everything under it stays together if it fits in **200 words**. | One piece holds one rule. A larger piece would blur several rules into one vector. |
| A longer clause is split into its sub-clauses, and so on down the outline. A single clause over 200 words is cut at sentence ends. | No sliding-window overlap is needed, because cuts follow the policy's own outline. |
| A lead-in of **15 words or fewer** ("The following criteria apply:") is not a piece of its own. It is carried into each child's text. | A child such as "c. within 5 days" makes sense only with its lead-in. |
| Every piece has a **search text**: policy number and title, section path, parent clause wording, then the clause. | "Within twelve months" means nothing without knowing it is about ECM authorization. |
| Every piece keeps its id (e.g. `GG.1354:II.G.2`), page numbers, and the APLs and policies it mentions. | Alex's citations need the clause and page. |

A coverage check counts the words in Policy and Procedure and the words that ended up in pieces. Any policy under 98% is reported in `split_report.json`, along with unplaced lines, duplicate numbering in the source PDFs, and pages that look like pictures or diagrams.

### Definitions

| Source | Entries |
|---|---|
| AA.1000, CalOptima's master Medi-Cal glossary | 781 definitions |
| The glossaries of the other 249 policies | 3,790 entries |
| After merging identical wordings | **2,331 distinct definitions** |

When Reed reads a clause, `defined_terms.py` attaches the definitions of the terms it uses. It takes the clause's **own policy's definition first**, and otherwise the **AA.1000 glossary**. Terms that appear in the question come first, up to 60 per question. A definition can be quoted as evidence: "Terminally Ill" defined as "a life expectancy of six months or less" answers a question about that prognosis.

### Output files

| File | Contents |
|---|---|
| `data/policies/policies.jsonl` | One record per policy: header, Purpose, outline, references, revision history, definitions used |
| `data/policies/chunks.jsonl` | The 7,755 clause pieces: id, text, search text, pages, mentions |
| `data/policies/definitions.jsonl` | The 2,331 definitions, each listing the policies that use it |
| `data/policies/tables.json` | Table layouts, so the app can show a table as a grid |
| `data/policies/split_report.json` | The splitter's health check per policy |

---

## 5. Search

`build_index.py` builds three indexes over the pieces:
- **Meaning index.** bge-large-en-v1.5, 1,024 dimensions, local. The longest search text is 409 tokens, under the model's limit of 512, so nothing is cut off.
- **Keyword index.** BM25, using `bm25s`. Before indexing, words are normalised: "twelve (12)" becomes 12, stems are merged, and ids such as GG.1503 and APL 25-008 are kept whole.
- **Policy-summary index.** One entry per policy, built from its title, Purpose and headings.

For each question or rule, `search.py` does the following:

| Step | Rule |
|---|---|
| Rewrite | "The MCP" / "MCPs" becomes "CalOptima Health", because the policies use the plan's name. Phrases about other plans ("the previous MCP") are left alone. |
| Rank | Every clause is ranked by meaning (exact cosine over all 7,755 vectors, no approximate index), by keywords (weight 0.5) and by its policy's match (weight 0.5). |
| Fuse | Reciprocal Rank Fusion: each list adds weight ÷ (60 + rank), down to rank 200. |
| Top 8 | The 8 best clauses. |
| Program preference | For a guide rule from a program (ECM), the program's policies (FF.4002, GG.1353, GG.1354, GG.1356) get 3 of every 4 slots. The fourth goes to the best clause from anywhere else. |

### What Reed reads around the top 8

| Addition | Rule | Why |
|---|---|---|
| Neighbours | The clause before and after each top clause, if it also ranks in the top 50. At most 4. | Found the hospice Q25 answer and the ECM 5-working-day conflict. |
| Whole items | If a clause belongs to a lettered item of 400 words or fewer, Reed reads the whole item. | A "…; and" list is never read half-way. This was the biggest single gain (26 → 30 of 33 on the verdict test). |
| Policy ↔ Procedure link | Section II states the duty and Section III says how it is done. The matching item from the other section is added if it ranks in the top 100. At most 4. | Duties and their mechanics are often in different sections. |
| Second look | If Reed answers "not covered" but says a shown clause points to another policy ("in accordance with GG.1508"), that policy is searched and its best 3 clauses go in a second request. At most 2 policies. | Follows a reference only when Reed asks for it. Following every reference added noise. |

On average Reed reads about 1,300 words per question.

---

## 6. The verdict

### Parts with roles (Haiku 5.5)

A question often holds several demands. Haiku splits each question once, and the split is saved, so every re-run judges the same parts. Each part has a role:

| Role | Meaning | Example |
|---|---|---|
| demand | The policy must state it. | "MCPs must authorize hospice within 24 hours" |
| detail of N | A specific of part N, judged on its own. | "…including weekends" |
| follows from N | A restatement, met when part N is met. | "Therefore MCPs follow the same standard" |

For the 64 hospice questions the split gave 153 demands, 19 details and 5 follows.

### Reed's judgement (Sonnet 5.5)

Reed receives:
- the question and its parts;
- the APL passage the question was written from, as background, never as extra demands;
- the clauses found, with ids, titles and pages;
- the attached definitions.

It returns JSON matching a fixed schema: for each part, a status (met / conflict / not_met), a quote, the clause id and a short note.

The main rules in `prompts/verdict_system.md`:

| Rule | Example |
|---|---|
| Judge the duty, not the words around it | A reason ("to prevent delays") or a legal source ("under W&I Code 14197") need not be in the policy. |
| The same duty stated the other way round counts | "Shall authorize ECM for Members who meet a Population of Focus" meets "must not deny ECM to …". |
| Permissions cannot conflict | "MCPs *may* extend by 14 days" obliges nothing. |
| Lists must be complete | Items joined by "and" all apply; items joined by "or" are alternatives. |
| General clauses count, with a flag | "All Members" covers hospice members, and the note says hospice is not named. |
| Other programs do not count | A OneCare-only clause does not meet a Medi-Cal requirement. |
| "Stricter" is judged by its effect | Stricter on the plan is met. Stricter on members or providers ("and" where "or" is required) is a conflict. |
| Strict on substance | A wrong "covered" is the costliest mistake, because Alex would submit a citation the regulator rejects. When in doubt, the part is not met. |

### What code decides, not the model

| Check | Behaviour |
|---|---|
| Quote check | Every quote must appear word for word in the cited clause, a sub-item, its parent or a definition. If it does not, the part becomes not_met with the note "quote not found". |
| Page tracing | The quote is traced to the exact sub-item and page. |
| Follows-from | Set to met with part N's citation when part N is met. |
| Overall verdict | **covered** = every part met; **conflict** = any part in conflict; **partial** = some met, none in conflict; **not_covered** = none met. **Yes** only when covered. |

The model never decides the final answer, and it cannot invent a citation that reaches Alex.

---

## 7. The Guide-updates job

| Step | What happens | Cost |
|---|---|---|
| 0. Read the guide | `guide_structure.py` reads the PDF by its formatting: headings by font size, lists, tables, footnotes and the "Updated January 2026" markers. Every sentence gets a stable id such as `p101.s03`. | free |
| 1. Choose parts | **Updated markers only** (22 parts, about 9,400 words), **full sweep** (58 parts, about 41,800 words), or **sections Alex ticks**. | free |
| 2. Extract rules | One Sonnet call per part turns the text into rules. Each rule has a strength, an actor, the obligation, a yes/no question for the P&Ps, and the sentence ids it came from. Reed cites ids and never retypes the guide. | about $0.05 per part |
| 2a. Check the extraction | Every sentence must be used by a rule or ruled out with a reason. `rule_checks.py` checks that every number, unit and month in a rule appears in its source sentences ("5 calendar days" is not "five (5) working days"). A rule that fails is flagged for Alex. | free |
| 3. Check the rules | Each rule goes through the same search and verdict as a question. A rule already checked is skipped unless the rule, or a policy it relied on, has changed. | about $0.035 per rule |
| 4. Gaps | `gaps.py` lists what is not covered, by tier, conflicts first. Alex accepts or changes each item. Export as CSV. | free |

A rule's strength puts it in a tier, and the tier decides how a gap is shown:

| Tier | Strengths | If the P&Ps don't have it |
|---|---|---|
| Gap | must, must not, expected, right, change | Out of compliance |
| Recommended | should, may | "Not adopted", not a violation |
| Context | scope, exempt | Shown for information; not checked |

---

## 8. The app

FastAPI serves a single page of plain JavaScript. There is no build step. TypeScript checks the JavaScript as it is (`checkJs`).

| Tab | What Alex does there |
|---|---|
| **Questionnaire** | Open a questionnaire, or upload a new one with its APL, or type her own questions. Each card shows Yes/No, the verdict, Reed's explanation, a thought-process line per part, the citations (pre-selected, editable) and every other clause Reed saw. "Open in full P&P" jumps to the clause, marked in yellow within the policy, with a bar to return to the same question. Accept or change each answer. When all are approved: the filled form as PDF and CSV, plus a drafted email to her manager listing what is not covered. |
| **Guide updates** | Upload a guide, choose the parts, review and edit the extracted rules, run the check after a cost estimate, then work through the gap list. |
| **Policies** | Browse the library with tables shown as grids. Add, replace or retire a P&P: the new PDF is split and previewed first, and only new clause texts are embedded. The library is swapped in one step, and every change is logged in `library/changes.jsonl`. |
| **Profile** | Alex's journal: every decision she made, on either job, with the time, the item, Reed's verdict, her verdict, any citations she changed and her note. |

**Reed's figure.** A small three.js figure shows Reed's state with four moods: idle, thinking (while a job runs), happy (when it finishes) and concern (when something needs Alex's attention).

**Upload checks.** A file that cannot be read is refused with the reason in plain words, and nothing is added. Examples: not a questionnaire, a scan with no text, a damaged or locked PDF, missing or merged questions, or an APL other than the one the questions cite. Warnings are shown for:
- an APL that matches weakly;
- a questionnaire uploaded without its APL;
- a P&P page that looks like a picture or diagram, whose text the splitter cannot read.

**Jobs.** Billed work (answering, extracting, checking) runs as a background job with progress. Alex can keep working meanwhile.

---

## 9. Cost control

`llm.py` is the only file that calls the model.

| Feature | Detail |
|---|---|
| Structured output | Every call uses a JSON schema, so answers always parse. |
| Prompt caching | The long instructions are cached, so later calls read them at a tenth of the input price. |
| Response cache | Every response is saved under a hash of its request. Repeating a request costs nothing. |
| Ledger | Every billed call is logged with tokens and dollars in `data/llm/ledger.jsonl`. |
| Estimates first | Billed scripts have `--dry-run`. The app shows an estimate and needs the passcode before any billed action. |
| Model per task | Haiku for the cheap split, Sonnet for judgement. Opus was tested and was not more accurate (see [EXPERIMENTS.md](EXPERIMENTS.md)). |

Typical costs:

| Task | Cost |
|---|---|
| A 64-question questionnaire | about $2.10 |
| One guide rule | about $0.035 |
| The 121 ECM rules | $4.22 |
| Re-running anything unchanged | free |

---

## 10. Deployment, persistence and CI

| Piece | How |
|---|---|
| Code | GitHub: `jeeven0099/Reed-Readily` |
| Live app | Hugging Face Docker Space `gven99/reed-readily` (CPU, 16 GB). The image bakes in the search model and the built index, so a cold start downloads nothing. |
| Saved work | `persist.py` restores `data/app` and `data/llm` from a **private** Hugging Face dataset at start, uploads changes every 2 minutes, and uploads once more at shutdown. It refuses a public dataset. If the restore fails, saving stays off for that run. |
| CI | `.github/workflows/ci.yml`: ruff, pytest (132 tests), and the TypeScript check on every push. On `main` it then builds the Docker image, runs the smoke test (page, API, health, passcode lock, and a real search with the network blocked), and uploads to the Space. |
| Keep-awake | `.github/workflows/keep_awake.yml` visits `/api/health` every 6 hours when the `KEEP_AWAKE` variable is `true`. It doubles as an uptime check. |

---

## 11. Security

| Concern | Handling |
|---|---|
| API key | Read from `.env` locally or the Space's secrets. Never in the repository or the image. |
| Billed or saving actions | Need the passcode (`APP_PASSCODE`). Without it the site is read-only. |
| Saved work | Kept in a private dataset. The health check shows whether saving is on, never the dataset name or error text. |
| Uploaded PDFs | Read in a staging folder and checked before anything is added to the library. |
| Model output | Never trusted for citations: every quote is checked against the clause text in code. |

---

## 12. Key design decisions

| Decision | Instead of | Why |
|---|---|---|
| Search, then Reed reads the top clauses | Reed reads every P&P in full against every rule | About 14 million tokens per guide run, too costly. The search test shows the right clause is read for 45 of 47 labelled questions. |
| Local embeddings (bge-large) + BM25 | A paid embedding API | No second key and no per-query cost. Keyword search catches exact terms ("72 hours", APL numbers). |
| Exact cosine over all vectors | An approximate index (HNSW) | 7,755 vectors take milliseconds, and an approximate index can miss a clause. Section 13 revisits this for the target architecture. |
| Clause links taken from the text | GraphRAG | GraphRAG would send the whole library through a model before the first question. The splitter already extracts the links that matter (parent/child, cites policy, cites APL) for free, and each one traces to the PDF. |
| No reranker | bge-reranker-large or v2-m3 | Not more accurate once neighbours, whole items and the link were in, and 17–27 seconds slower per question. |
| Quotes and verdict decided in code | Trusting the model's verdict | A made-up quote or a lenient overall verdict can never reach Alex. |
| Sonnet 5.5 for verdicts | Opus 5.5 | On the 33-item test Sonnet was as accurate or better, at a lower price. |
| Strict verdict mode | Lenient (several quotes combined) | Lenient cost more and was no more accurate. |
| Medi-Cal policies only | All 373 | The questionnaire and guide are Medi-Cal. OneCare- or PACE-only clauses cannot meet a Medi-Cal rule. |
| "Updated January 2026" parts first | The whole 145-page guide | The ECM policies were last revised in Aug–Sep 2024, so the updated parts are where the new gaps are. A full sweep stays available as an option. |

---

## 13. Target architecture (planned, not built)

The present build keeps everything in files and in one server process (sections 2 and 10). That suits one analyst. For Alex and her colleagues using it every day, storage moves to Postgres, and search moves to a second Postgres database that serves only as an index:

```
  client  ─────────────►  app server  ─┬──► search database   Postgres + pgvector: index, not source of truth
  (Alex's browser)        (FastAPI +   │
                           readily/ +  ├──► Postgres          source of truth
                           embedding   │
                           model)      └──► Reed              Anthropic API (billed)
```

| Box | What it does | What it holds |
|---|---|---|
| **client** | Alex's browser, with the present app's screens. | Nothing. |
| **app server** | `app/server.py` and `readily/`: the question rewrite and tokens, the additions of section 5 (neighbours, whole items, the Policy ↔ Procedure link), the verdict and its quote checks, and the jobs. | Nothing of its own, so it can be restarted or run on two machines. |
| **embedding model** | bge-large-en-v1.5, loaded inside the app server on first use (`embedder.py`). The same model and query prefix are used for the index and for questions. | Nothing of its own: every vector it makes is kept in Postgres, so a question asked again, or asked after a restart, is not embedded again. |
| **search database** | A second Postgres database with pgvector. It runs the whole search as one SQL query and returns piece ids in order. | For each clause piece and each policy summary: its id, its vector, filter fields (policy, program, line of business, document version) and its term counts. Plus the corpus statistics BM25 needs: the number of pieces, their average length, and how many pieces use each term. Nothing that cannot be rebuilt from Postgres. |
| **Postgres** | Documents and their versions, clause text with pages, definitions, guide rules, questionnaire items, verdicts with their evidence, Alex's reviews and journal, jobs and the spend ledger: the data model in [design.md](design.md) section 5. | The source of truth. |
| **Reed** | Sonnet 5.5 for verdicts and rule extraction, Haiku 5.5 for question splits. Called only by the app server. | Nothing. Every call and its cost is recorded in Postgres. |

### One search

| Step | Where | What happens |
|---|---|---|
| 1 | app server, embedding model | The question is rewritten ("the MCP" becomes "CalOptima Health"), turned into a vector, and cut into tokens by Readily's tokeniser (section 5). |
| 2 | search database | One SQL query runs the three parts below and returns the top piece ids in order. |
| 3 | app server, Postgres | Neighbours, whole items and the Policy ↔ Procedure link are added, using the piece order and section links stored in Postgres. |
| 4 | Postgres, Reed | Postgres returns the text, page, policy and definitions for the chosen ids, and the app server sends them to Reed. |

Inside the query in step 2:

| Search | How it runs |
|---|---|
| Meaning | pgvector compares the question's vector with the pieces' vectors (the 200 nearest) and with the policy summaries' vectors. |
| Keywords | SQL computes BM25 from the stored term counts and corpus statistics (the 200 best pieces, and the best policies). The formula and settings are bm25s's (Lucene variant, k1 = 1.5, b = 0.75). |
| Combined ranking | SQL merges the rankings by RRF with today's weights (section 5): meaning 1, keywords 0.5, policy match 0.5, K = 60, down to rank 200. |

BM25 is computed from stored counts, not by Postgres's own full-text ranking (`ts_rank`), for two reasons. `ts_rank` is a different formula. And full-text search uses Postgres's English stemmer, while Readily's tokeniser keeps ids such as GG.1503 and APL 25-008 whole and turns "twelve (12)" into 12. With the counts made by Readily's tokeniser, the keyword ranking stays the one measured today.

### Keeping the index in step with Postgres

| Rule | Why |
|---|---|
| Postgres stores each piece's vector, with the model name, next to its text. | The search database can be rebuilt from Postgres at any time without embedding again. Changing the embedding model is a deliberate full re-embed. |
| Every change is written to Postgres first, together with a row in an outbox table ("add these pieces", "remove these"). A worker applies the outbox to the search database. | If the second write fails, the change waits in the outbox. The index never points at a clause that Postgres does not have. |
| When a policy is added or removed, its pieces, their term counts and the corpus statistics change in one transaction. | BM25 never mixes old and new statistics. |
| Every indexed piece carries its document version. When the text is fetched in step 4, ids that are not part of a current version are dropped. | A revised policy never shows its old text, even before the index has caught up. |
| At start and once a day, a check compares the piece ids of each document version in both databases. | A stale or partial index is found and rebuilt, not trusted. |

### What changes from today

| Today | Target | Why |
|---|---|---|
| JSON files, copied to a private dataset every 2 minutes (section 10) | Postgres | Several analysts, safe concurrent edits, and history queries ("which verdicts relied on GG.1354?"). |
| Vectors and the BM25 index in the web server's memory, fused in Python | A search database that runs meaning, keywords and RRF in one SQL query | Adding or removing one policy at a time, filtering by policy or program inside the search, and keeping the index apart from the record, so search load never slows Alex's saves. One technology (Postgres) for the team to run. |
| The embedding model inside the web server | The same, with its vectors kept in Postgres | One Space to run. The model needs 1.7 GB of memory and 0.3 s per question on the CPU (EXPERIMENTS.md 3.18), which one app server carries. A separate embedding service was built and tested: its vectors matched the local model's and search results were identical. It was set aside because, with one app server, it adds a second Space, a shared key and a network call without making anything better. |

### Still to decide

| Question | Options | Decided by |
|---|---|---|
| Vector index | Exact search (no index), HNSW, or IVFFlat, and their search settings. At today's 7,755 pieces exact search is fast; an approximate index can miss a clause. | The search test on LegalBench-RAG, which runs all three (EXPERIMENTS.md). |
| Filtered search | With an approximate index, a filter (one program's policies) can leave fewer than 200 results. pgvector 0.8 adds iterative index scans for this. | Needed only if search is filtered inside the query. |
| Embedding model in its own service | Keep it in the app server, or move it to a service of its own that every part calls. | Worth moving when something outside the app server needs vectors (a worker on another machine, rebuilding the index from a laptop, or two app servers each loading 1.7 GB), or when embedding a large upload slows the searches Alex is waiting on. `embedder.py` is the only place that would change. |
