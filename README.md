# Readily Module: Reed Readily

Reed Readily is a compliance assistant for **Alex**, a compliance analyst at CalOptima Health (a Medi-Cal managed care plan). Reed reads the plan's Policies and Procedures (P&Ps) and does two jobs:

| Job | Input | What Reed produces |
|---|---|---|
| **Questionnaire** | A DHCS regulatory questionnaire (the default is the 64-question hospice questionnaire written from APL 25-008) | For each question: Yes/No, a verdict, the policy quotes with page numbers, and a short explanation. Alex reviews each answer, and the app fills in the form. |
| **Guide updates** | A DHCS policy guide (the default is the ECM Policy Guide, "Updated January 2026") | The guide's new rules, each checked against the P&Ps. Alex sees only the gaps and conflicts. |

Reed runs on Anthropic's API in two tiers: Sonnet 5.5 gives the verdicts and Haiku 5.5 splits each question into its parts. Everything else runs on the app's own server and is free: reading the PDFs, building the search indexes, searching, and checking quotes. Every billed call is cached, recorded with its cost, and estimated before it runs.

**Live app:** https://gven99-reed-readily.hf.space

**Demo video:** https://drive.google.com/file/d/1tsZyg2jBzFe04LuNnkOOtm0Jc3GvboRI/view?usp=drive_link

| Document | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the whole system is built: each part, the databases, deployment and setup commands, security, key design decisions |
| [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) | Every variation tried, on every test set, with its numbers and the decision taken |
| [docs/FUTURE_WORK.md](docs/FUTURE_WORK.md) | What comes next, and the evidence behind each item. It opens with [what was deliberately not built](docs/FUTURE_WORK.md#deliberately-not-built) and why, and covers [HIPAA compliance](docs/FUTURE_WORK.md#6-hipaa-compliance). |
| [docs/WORK_JOURNAL.md](docs/WORK_JOURNAL.md) | The build timeline |
| [docs/design.md](docs/design.md) | Platform design notes: data model and continuous use |

---

## 1. The system at a glance

```
 GitHub ── push to main ──► CI: lint · unit tests on a throwaway Postgres · Docker build · smoke test
                                                        │ deploy
                                                        ▼
 Alex's browser ◄──────► Hugging Face Space (Docker)
                         app server: FastAPI + readily/ + embedding model (bge-large-en-v1.5)
                         tabs: Questionnaire · Guide updates · Policies · Profile
                            │                │                        │                     │
                            ▼                ▼                        ▼                     ▼
                         Reed             main database            vector database       private dataset
                         Anthropic API    Supabase Postgres,       Supabase Postgres,    on Hugging Face:
                         Sonnet 5.5       schema "readily":        schema "search":      uploaded PDFs
                         Haiku 5.5        the source of truth ──►  an index, rebuilt
                         (billed)                          outbox  from the main one
```

| Part | What it does | What it holds |
|---|---|---|
| **Alex's browser** | The app's four tabs. | Nothing. |
| **App server** (Hugging Face Space) | Runs the jobs: questionnaire prep, search, Reed's verdicts and their checks, the Guide-updates job, policy changes, and a worker that keeps the vector database in step. Loads the embedding model, which turns text into vectors locally and for free. Shows times in US Central time. | Nothing that is not also in the main database. |
| **Main database** | Everything the app saves. The database itself enforces the rules that matter: the journal and the spend record cannot be edited or deleted, and every change to Reed's answer or Alex's review is journaled by a trigger, so no code path can skip it. | Every version of every policy, its clauses, definitions and vectors; APLs; questionnaires and guides with their questions and rules; Reed's answers part by part, with every clause he read; Alex's reviews; the journal; every paid call and its cost. |
| **Vector database** | Ranks the clauses for a question in one SQL query: meaning (pgvector), keywords (BM25) and policy match, fused by RRF (section 4). | Each current policy's clause vectors and keyword counts. Nothing that cannot be rebuilt from the main database. |
| **Reed** | Sonnet 5.5 for verdicts and rule extraction, Haiku 5.5 for question splits. | Nothing. Every call and its cost is recorded in the main database. |
| **Private dataset** | Keeps the PDFs Alex uploads, so they survive restarts. | Policy PDFs and questionnaire forms. |
| **GitHub and CI** | Every push runs lint, the unit tests (against a throwaway Postgres with pgvector) and a TypeScript check. A push to `main` also builds the Docker image, smoke-tests it, and deploys it to the Space. | The code. |

The main and vector databases are two schemas in one Supabase project. The vector database can move to its own server by setting `SEARCH_DATABASE_URL`, with no code change. Without `DATABASE_URL`, the app runs on JSON files instead, for a laptop and the offline scripts. Deployment is described in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) section 10, and the database commands in section 13.

---

## 2. How the pipeline works for each job

Both jobs share the same search and verdict steps. Only their input differs: questions from a questionnaire, or rules extracted from a guide.

### Questionnaire

![Questionnaire pipeline: read the questionnaire, find what Reed reads, then the verdict, checks and Alex's review](docs/images/questionnaire_pipeline.png)

| # | Step | What happens | Cost |
|---|---|---|---|
| 1 | Read the questionnaire | The PDF is read into numbered questions, with the APL pages each one cites. A file that cannot be read is refused with the reason (section 8). | free |
| 2 | APL passage | Finds the APL 25-008 sentences each question was written from. Reed reads them to understand the question; they are never judged as extra demands. | free |
| 3 | Parts with roles | Haiku splits each question into its separate demands, once (section 5). | about $0.02 for 64 questions |
| 4 | Search | The vector database ranks the clauses; the app server adds neighbours, whole items and the Policy ↔ Procedure link (section 4). | free |
| 5 | Verdict | Sonnet gives each part a status with a quote and clause id (section 7). | about $0.033 per question |
| 6 | Checks in code | Every quote is checked word for word against the clause it cites; the overall verdict is worked out from the parts, not taken from the model. | free |
| 7 | Alex's review | Alex accepts or changes each answer and its citations; each decision is journaled (section 8). | free |
| 8 | Outputs | The filled-in form (PDF and CSV) and a draft email to her manager listing what the policies do not cover. | free |

### Guide updates

![Guide-updates pipeline: read the guide, turn each part into rules, then check each rule against the P&Ps](docs/images/guide_updates_pipeline.png)

| # | Step | What happens | Cost |
|---|---|---|---|
| 1 | Read the guide | The guide PDF is read by its formatting; every sentence gets a stable id. | free |
| 2 | Choose parts | The "Updated January 2026" parts, the whole guide, or sections Alex ticks. | free |
| 3 | Extract rules | Sonnet turns each part into rules, each with its strength, actor and a yes/no question for the P&Ps. | about $0.05 per part |
| 4 | Check the extraction | Every sentence must be used by a rule or ruled out with a reason, and every number and unit in a rule must appear in its source sentences. | free |
| 5 | Search + verdict + checks | The same as steps 4–6 above, for each rule. | about $0.035 per rule |
| 6 | Gaps | Only what is not covered is shown, grouped by tier, conflicts first. Alex accepts or changes each, and exports a CSV (section 9). | free |

A policy added or replaced in the Policies tab feeds both jobs: its clauses are searchable as soon as the vector database is updated, and answers that relied on a changed clause are flagged for a recheck (section 10).

---

## 3. Building the search indexes

### From PDF to clauses (`readily/split_policies.py`)

The splitter reads each P&P PDF by its **layout** (position, indentation and bold text), not with a model, so it is free and gives the same result every time.

| Rule | Detail |
|---|---|
| **Medi-Cal only** | Only policies with the Medi-Cal box ticked are kept: 251 of the 373 PDFs. |
| **Sections** | Only **POLICY** and **PROCEDURE** are cut into searchable clauses. DEFINITIONS go to the definitions; PURPOSE, references and revision history stay on the policy record. |
| **Piece size** | A clause and its sub-clauses stay together as one piece up to 200 words; a longer clause is cut at its sub-clauses. |
| **Lead-ins** | A short "...shall:" lead-in is carried into each child's search text, so "a. within 5 days" still says *what* must happen within 5 days. |
| **Tables** | One table row is one clause, and the grid is kept so the Policies tab can show it as a table. |
| **Labels** | Every clause gets its outline label and pages, e.g. `GG.1503:III.A.1.a`, pp. 4–5. Citations use these. |
| **Search text** | `policy number – title`, the section name, the parent clauses' lead-ins, then the clause itself. |

The result: **7,755 clauses** from 251 policies, and **2,331 definitions**.

**Definitions** (`readily/defined_terms.py`). Reed is always given the definition of every defined term in the clauses he reads and in the question: the clause's own policy first, else the plan's Medi-Cal Glossary of Terms (AA.1000). Definitions are given to Reed for reading, not used to find clauses (section 6 shows why).

### The indexes

| Index | What it is |
|---|---|
| **Meaning** | Each clause's search text turned into a 1,024-number vector by **bge-large-en-v1.5**, run locally. |
| **Keyword** | BM25 over the same text. Words are normalised first: numbers written as words become digits ("five (5)" → 5), and words are stemmed. Ids such as GG.1503 and APL 25-008 stay whole. |
| **Policy summaries** | One vector and one keyword entry per policy (title, purpose, headings), so a question can also match the right *policy* as a whole. |

Every vector is stored in the main database next to its text and model name, so nothing is embedded twice, even after a restart. The vector database is filled from the main one: each current policy's vectors and keyword counts, and the corpus statistics BM25 needs.

| When | What happens |
|---|---|
| A policy is added, replaced or retired | Only new clause texts are embedded. The change and an outbox entry are written to the main database in one transaction, and the vector database is updated at once. If that fails, a worker retries every 60 seconds. |
| `python readily/search_db.py check` | Compares the two databases (versions, text, vectors, keyword counts). Changes nothing. |
| `python readily/search_db.py rebuild` | Indexes every current policy again from the main database, with no new embedding. |

---

## 4. Search

For each question, search returns the clauses Reed will read. It is **exact**: the question is compared with every clause vector, so it never misses a clause the way an approximate index can (section 6).

### Ranking (in the vector database)

| Step | Rule | Setting |
|---|---|---|
| Plan name | "the MCP" / "MCPs" in the question becomes "CalOptima Health", since the policies use the plan's name. Phrases about other plans ("another MCP") are left alone. | |
| Meaning rank | Every clause, by cosine similarity to the question. | weight **1** |
| Keyword rank | Every clause, by BM25. | weight **0.5** |
| Policy rank | Each clause also gets its policy's rank against the question. | weight **0.5** |
| Fusion | The three ranks are combined by Reciprocal Rank Fusion: each list adds weight / (60 + rank), down to rank 200. | `K = 60` |
| Top 8 | The 8 best clauses. | `k = 8` |

### What Reed reads around the top 8 (on the app server)

| Addition | Rule | Setting |
|---|---|---|
| **Neighbours** | The clause just before and just after each top clause, in the same section, if it also ranks in the top 50. | at most 4 added |
| **Whole items** | If a found clause belongs to a lettered item (e.g. `II.F`) of at most 400 words, Reed reads the whole item, with all its sub-items, lists and tables, so a "...; and" list is never read half-way. | 400 words |
| **Policy ↔ Procedure link** | A P&P states a duty in Section II (Policy) and how it is carried out in Section III (Procedure). If a found clause points to "Section III.F", that item is added. Otherwise, the best-matching item from the other section of the same policy is added if it ranks in the top 100. | at most 4 added |
| **Second look** | If Reed answers "not covered" but says a shown clause points elsewhere for the detail ("in accordance with GG.1508"), that policy is searched on its own and its best 3 clauses go to Reed in a second request. | at most 2 policies |

A typical hospice question sends Reed about 12 pieces, around 1,270 words: 0.3% of the library.

---

## 5. Preparing the questionnaire

| Step | What it does | Cost |
|---|---|---|
| **Read** | Reads the questionnaire PDF: question number, text, and the APL pages it references. | free |
| **APL passage** | Finds the APL 25-008 sentences each question was written from, with the section heading and any list the question refers to ("the listed hospice services"). This explains the question; it is never judged as extra demands. | free |
| **Parts with roles** | Haiku splits each question into its separate demands, once, and the result is saved so every re-run judges the same parts. Each part has a role: **demand** (the policy must say it), **detail of N** (a specific of part N, such as a time limit, judged on its own) or **follows from N** (a restatement such as "therefore, MCPs follow the same standard", met when part N is met). | about $0.02 for 64 questions |

---

## 6. Tests and evaluations: why each setting was chosen

Search decides what Reed reads, so each search setting was measured before it was kept. The main test is an outside benchmark, **LegalBench-RAG** (Pipitone & Alami, 2024): legal questions over contracts where lawyers marked the exact text that answers each one. We used 585 questions over 51 contracts from its four datasets (privacy policies, NDAs, merger agreements, commercial contracts), cut into 500-character pieces as in the paper. The measure is **recall@k**: the share of the answer's text found in the top k pieces. Reed reads about the top 8 plus additions, so **k = 8** is the depth that matters.

All of it ran locally and was free, except the question-split row (Haiku, $0.05 in total).

### Search methods (recall@k, %)

| Method | k=1 | k=4 | k=8 | k=16 | Decision |
|---|---|---|---|---|---|
| Meaning only | 4.3 | 15.9 | 24.8 | 31.4 | |
| Keyword only | 2.1 | 7.6 | 12.4 | 18.1 | |
| Meaning + keyword | 4.0 | 12.8 | 21.4 | 30.1 | |
| Readily's ranking: meaning + keyword + policy match | 4.3 | 13.5 | 22.5 | 31.8 | in use |
| **+ neighbours** | **8.4** | **21.7** | **29.5** | **37.7** | **in use** |
| + at most 7 pieces per document | 4.3 | 13.5 | 21.6 | 24.0 | off |
| + definitions in the keyword text | 3.8 | 14.2 | 23.2 | 31.5 | off |
| + glossary expansion of the question | 4.3 | 13.7 | 22.3 | 31.8 | off |
| + definition layer as a fourth signal | 3.8 | 13.4 | 22.3 | 31.6 | off |
| + question split, each part searched | 4.3 | 13.6 | 22.3 | 31.8 | off |
| + reranker on the top 20, then neighbours | 7.9 | 23.4 | 31.8 | 38.7 | off |
| + reranker on the top 40, then neighbours | 7.4 | 22.6 | 32.1 | 40.1 | off |

### Embedding model (recall@k with neighbours, %)

| Model | k=4 | k=8 | k=16 | One question | Memory |
|---|---|---|---|---|---|
| bge-small-en-v1.5 (384 numbers) | 19.0 | 26.3 | 33.3 | 25 ms | 0.6 GB |
| bge-base-en-v1.5 (768) | 20.1 | 28.1 | 36.9 | 83 ms | 0.9 GB |
| **bge-large-en-v1.5 (1,024)** | **21.7** | **29.5** | **37.7** | 280 ms | 1.7 GB |

### Search in Postgres (recall@8, %)

| Setting | Recall@8 | Same top 200 as exact search | Decision |
|---|---|---|---|
| Ranking in Python, in memory (the file version) | 29.5 | 100% | |
| **SQL, exact vector search** | **29.5** | **100%** | **in use** |
| SQL, HNSW index (ef_search 200 / 400) | 29.5 / 29.5 | 98.6% / 99.8% | off |
| SQL, IVFFlat index (1 / 3 probes) | 26.0 / 29.7 | 71.9% / 89.0% | off |
| **BM25 computed in SQL from stored counts** | same as bm25s: identical top 200 on 585 of 585 questions | | **in use** |
| Postgres's own text ranking (`ts_rank`) | 27.9 fused (12.4 → 8.9 on keywords alone), and 319 ms against 50 ms | | off |

### What each result decided

| Setting | What the tests showed | Decision |
|---|---|---|
| **bge-large** | Best at k = 4–16, the depth Reed reads. 0.3 s per question is small next to Reed's answer, which takes tens of seconds. | Kept |
| **Neighbours** | The largest gain of any change: recall@8 22.5 → 29.5, in every dataset. | On |
| **Keywords at weight 0.5** | On these contracts, keywords lowered recall at k ≤ 8 (24.8 → 21.4), because 500-character fragments of boilerplate share common contract words. On CalOptima's own labelled questions, which use whole clauses, weight 0.5 found the most right clauses (hospice 14 of 15, ECM 11 of 12), and turning keywords off buried an exact-term conflict (ECM rule A36, rank 5 → 27). | Kept at 0.5, set on our own policies |
| **Policy match** | +1.1 points over meaning + keyword. | On |
| **Cap per document** | Hurt badly (k=16: 31.8 → 24.0), because the answers to one question sit in one document. In the hospice questionnaire, GG.1503 really is the right policy for most questions. | Off |
| **Definitions used for search** (in the keyword text, glossary expansion, definition layer) | Within ±1 point on LegalBench; worse on our own sets (for example ECM MRR 0.49 → 0.33 with the layer), because clauses that merely use a defined term get lifted above the one that answers. | Off; definitions are given to Reed for reading instead |
| **Question split for search** | Neutral: only 21 of 585 questions split. | Off for search; the parts are used for the verdict |
| **Reranker** (bge-reranker-large) | +2.3 to +2.7 points at k=8, but about 30 seconds per question on CPU. On our own sets the right clause was already among what Reed reads, so it did not change what he reads. | Off |
| **Exact vector search** | HNSW matched on LegalBench, but on the app's own 223 searches it left a clause out of the meaning top 200 in 120 and changed what Reed reads in 8. Exact search takes about 150 ms against 130 ms. | Exact; an approximate index would be measured again before use |
| **BM25 from stored counts** | Gives exactly the keyword ranking that was measured. `ts_rank` is a different formula, scored lower and was 6× slower, and its stemmer splits ids such as GG.1503. | On |

The settings that depend on how CalOptima's P&Ps are built (the "MCP" rewrite, whole items, the Policy ↔ Procedure link, the second look) cannot be tested on contracts. They were tested on Readily's own labelled sets: 15 hospice questions, 12 ECM rules and 20 reworded questions written by a different model. With every setting above, Reed reads the right clause for 45 of those 47 questions. A further check, `search_parity.py`, runs all 223 searches the app makes on the files and on the databases: the first search, what Reed reads and the second look were the same in all 223. Details and every other experiment: [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

---

## 7. The verdict (`readily/verdict.py`, `readily/prompts/verdict_system.md`)

Sonnet 5.5 receives the question, its parts, the APL passage, the clauses found (with ids, titles and pages) and the definitions. It returns structured JSON: one status per part, with a quote and clause id for each.

### Status of each part

| Status | Meaning |
|---|---|
| **met** | A clause states the same obligation. The wording may differ if the meaning is the same ("by the next business day" meets "within one working day"). A stricter standard *on the plan* than required is met. |
| **conflict** | A clause covers the same thing but sets a **weaker** standard (14 days where 5 are required; "may" where "must" is required; a narrower group of members). A stricter condition on members or providers is also a conflict ("and" where the requirement says "or"). |
| **not_met** | No clause states it. Mentioning the topic, stating a purpose, or only pointing to another policy does not count. |

### Rules Reed follows

| Rule | Example |
|---|---|
| Judge what the plan must do, not the words around it | A reason in the question ("to prevent delays") or the law behind it does not have to appear in the policy. |
| The same duty stated the other way round counts | "shall authorize ECM for Members who meet a Population of Focus" meets "must not deny ECM to ...". |
| Permissions cannot conflict | "MCPs *may* extend by 14 days" obliges nothing, so it is met or not met, never a conflict. |
| Lists must be complete | "The following services" is met only if every item is stated. |
| General clauses count, with a flag | "All Members" covers hospice too. The part is met, and the note says hospice is not named. |
| Other programs don't count | A clause only for OneCare, Medicare or PACE members does not meet a Medi-Cal requirement. |
| Strict on substance | A wrong "covered" is the costliest mistake: Alex would submit a citation the regulator rejects. When in doubt, the part is not_met and the note explains why. |

### Checks done in code, not by the model

| Check | What happens |
|---|---|
| **Quote check** | Every quote must appear word for word in the clause or definition it cites. If it doesn't, the part becomes not_met, noted "quote not found". |
| **Page tracing** | When Reed read a whole item, the quote is traced to the exact sub-item and page it comes from. |
| **Follows-from** | A "follows from N" part is met with part N's citation when part N is met. |
| **Overall verdict** | **covered** = every part met; **conflict** = any part in conflict; **partial** = some met, none in conflict; **not_covered** = none met. **Yes** on the form only when covered. |

### Results

| Test | Result |
|---|---|
| 33 labelled verdicts (17 hospice, 16 ECM) | 30 right (29 exact, 1 acceptable), no false "covered", no rejected quotes, $1.03. Sonnet 5.5 was as accurate as Opus 5.5 at a lower price, and a lenient mode that combines several quotes was no more accurate and cost more. |
| All 64 hospice questions | 7 covered, 21 partial, 8 conflict, 28 not covered; 15 of the 17 hand-labelled questions right; no quote failed the check. A full run costs $2.10, and re-runs of unchanged questions are free (cached). |

---

## 8. Alex's review (Questionnaire tab)

| Feature | Behaviour |
|---|---|
| Each question card | Yes/No, verdict badge, Reed's explanation, **Reed's thought process** (one line per part with its status and note), and dropdowns for the **Citations** and the other **Clauses Reed saw**. |
| Choosing citations | Reed's citations are pre-selected. Alex can add or remove any clause she saw. |
| Open in full P&P | Every clause Reed saw has an **Open in full P&P** link. It opens the Policies tab at that clause, marked in yellow, with the rest of the policy around it. A **Back to questionnaire** bar returns to the same question and scroll position. |
| Accept / change | Alex accepts Reed's verdict or changes it. Every decision is journaled and shown in her **Profile**. |
| Form fill | When every question is approved, the app fills the questionnaire form (Yes/No + citations) and offers it as a PDF and CSV. |
| Manager email | The app **drafts** an email listing the questions the policies do not cover. Alex copies it into her own email. The app never sends email. |
| New questionnaires | Alex can upload a new questionnaire or type her own questions. Answering them is billed, so the app shows an estimate first. A file that cannot be read (not a questionnaire, a scan with no text, a damaged or locked PDF, questions out of order, an APL other than the one the questions cite) is refused with the reason in plain words, and nothing is added. |
| Passcode | Anything billed or saved requires the passcode. |

---

## 9. The Guide-updates job (`readily/guide_update.py`, Guide updates tab)

| Step | What happens | Cost |
|---|---|---|
| 0. Read the guide | `guide_structure.py` reads the PDF by its formatting (headings, lists, tables, footnotes, "Updated January 2026" markers). Every sentence gets a stable id such as `p101.s03`. | free |
| 1. Choose parts | **Updated markers only**, **full sweep** (the whole guide), or **sections Alex ticks**. | free |
| 2. Extract rules | One model call per part turns the guide text into rules, each with its strength, actor, obligation, a yes/no question for the P&Ps, and the sentence ids it came from. | billed, small |
| 2a. Check the extraction | Every sentence in the part must be used by a rule or ruled out with a reason. `rule_checks.py` checks that every number, unit and month in a rule appears in its source sentences ("5 calendar days" vs "five (5) working days"). A rule that fails is flagged for Alex. | free |
| 3. Check rules | Each rule goes through the same search + verdict as a question. A rule already checked is skipped unless the rule or a policy it relied on has changed. | about $0.035 per rule |
| 4. Gaps | `gaps.py` shows only what is not covered, grouped by tier, conflicts first. Alex accepts or changes each, and the decisions go to her journal. Export as CSV. | free |

### Tiers

| Tier | Strengths | If the P&Ps don't have it |
|---|---|---|
| **Gap** | must, must not, expected, right, change | Out of compliance |
| **Recommended** | should, may | Shown as "not adopted", not a violation |
| **Context** | scope, exempt | Limits on other rules; shown for information, not checked |

### Current result: ECM Policy Guide, "Updated January 2026" parts

132 rules were extracted: 70 gap tier, 51 recommended, 11 context. The 121 gap and recommended rules were checked for $4.22.

| Tier | Covered | Partial | Conflict | Not covered | Shown to Alex |
|---|---|---|---|---|---|
| Gap (70) | 28 | 6 | 3 | 33 | **42 gaps** |
| Recommended (51) | 8 | 4 | 0 | 39 | 43 not adopted |

---

## 10. Policies tab (`readily/policies_app.py`)

Alex can browse every policy, and add, replace or retire one.

| Step | What happens |
|---|---|
| Preview | A new PDF is split (section 3) and previewed first, with any pictures or diagrams flagged, since Reed reads only text. |
| Save | The new version, its clauses and definitions, a journal entry and an outbox entry are written to the main database in one transaction. Old versions are kept, so an old answer still names the exact text Reed read. Only new clause texts are embedded: local and free. |
| Answers that relied on it | An answer citing a clause whose wording did not change moves to the new version. One citing a changed or removed clause is flagged for a recheck. The database checks this when the change commits. |
| Vector database | Updated at once. If that fails, the change waits in the outbox and a background worker retries every 60 seconds, waiting longer after repeated failures (up to 30 minutes). The tab shows how many changes are waiting and the last error. Search reads only current versions, so a retired policy never shows its old text. |

Tables are shown as tables: column headings, then the rows, with a darker line between the groups of rows that are searched as one piece. An **Open in full P&P** link marks the exact rows Reed read.

---

## 11. Repository structure

```
readily-module-2/
├── app/                      the web app
│   ├── server.py             FastAPI: serves the page and the API behind the four tabs
│   ├── static/               the page: index.html, app.js (the tabs, filters and Reed's lines), app.css,
│   │                         reed.js (Reed's 3D figure, drawn with the bundled Three.js in vendor/)
│   └── types/                declarations for the TypeScript check of app.js
├── readily/                  the pipeline: both jobs, search, Reed's calls, the databases (table below)
│   └── prompts/              Reed's fixed instructions: the verdict (strict, and the lenient experiment), rule extraction
├── db/
│   ├── main/                 numbered SQL migrations of the main database (schema "readily")
│   └── search/               numbered SQL migrations of the vector database (schema "search")
├── data/                     the library as files, and every saved result (table below)
├── tests/                    the unit tests; fixtures/ holds two real P&P PDFs
├── docs/                     architecture, experiments, future work, work journal, design notes
│   └── images/               the two pipeline diagrams above (PNG, with the SVG source)
├── deploy/                   the Space's README header, and the smoke test CI runs before deploying
├── .github/workflows/        ci.yml (lint, tests, type check; on main also build, smoke test, deploy), keep_awake.yml
├── Dockerfile                the image the Space runs
├── requirements.txt          Python packages for the app; requirements-dev.txt adds the test tools
├── pyproject.toml            ruff and pytest settings
└── package.json, tsconfig.json   TypeScript, used only to type-check app.js
```

### `readily/`: what each script does

| Group | Script | What it does |
|---|---|---|
| **The tabs** | `questionnaire_app.py` | The Questionnaire tab: upload a questionnaire, answer it, Alex's review, the filled-in form and the draft email. |
| | `guide_update.py` | The Guide-updates tab: read a guide, choose parts, extract rules, check them, Alex's decisions, CSV and Word export. |
| | `policies_app.py` | The Policies tab: browse the library; add, replace or retire a policy. |
| | `answers_db.py` | The two jobs' records (questionnaires, guides, answers, reviews) in the main database. |
| | `persist.py` | Keeps uploaded PDFs in the private dataset (all of `data/app` and `data/llm` when running on files): restored at start, changes uploaded every 2 minutes, so they survive Space restarts. |
| **Reading documents** | `split_policies.py` | Splits each P&P PDF into clauses by its layout, not with a model (section 3). |
| | `defined_terms.py` | Finds the defined terms a clause uses, and their definitions: the clause's own policy first, else the glossary. |
| | `parse_questionnaire.py` | Reads a questionnaire PDF into numbered questions with the APL pages each cites. |
| | `apl.py` | Reads an APL and finds the passage each question was written from. |
| | `guide_structure.py` | Reads a guide PDF into headings, paragraphs, lists, tables and numbered sentences. |
| | `ecm_updates.py` | Maps the ECM Guide's "Updated January 2026" parts: pages, text, word count. |
| | `guide_register.py` | Lists the numbered sentences of each part, so the extraction can be checked. |
| | `guide_parts.py` | Cuts a guide into parts for the three choices: updated parts, whole guide, sections ticked. |
| | `textnorm.py` | Normalises text for keyword search: number words to digits, stemming, ids kept whole. |
| **Search** | `embedder.py` | Turns text into vectors with bge-large; the one place the embedding model is reached. |
| | `search.py` | The search over files: three rankings fused by RRF, then neighbours, whole items and the Policy ↔ Procedure link. |
| | `search_pg.py` | The same search, with the ranking done in the vector database. |
| | `search_db.py` | Fills, syncs and checks the vector database from the main one (`rebuild`, `sync`, `check`). |
| | `build_index.py` | Builds the indexes as files, for running without a database. |
| | `split_query.py` | Has Haiku split a question into parts with roles, once, and saves them. |
| **Reed** | `llm.py` | The only place that calls the model: structured output, prompt caching, a saved copy of every response, and its cost. |
| | `verdict_prompt.py` | Builds a verdict request: instructions, the requirement, the clauses found and their definitions. |
| | `verdict.py` | Decides one question or rule: search, Reed's verdict, quotes checked in code, the overall verdict worked out from the parts. |
| | `extract_rules.py` | Turns each guide part into rules, and checks every sentence was used or ruled out. |
| | `rule_checks.py` | Checks every number and unit in a rule against its source sentences. |
| | `gaps.py` | Turns checked rules into the gap list, by tier. |
| **Full runs from the command line** | `run_questionnaire.py` | Answers the whole questionnaire. |
| | `run_ecm.py` | Checks every extracted ECM rule and builds the gap list. |
| **Databases** | `db.py` | Connections, and the migrations in `db/` (`migrate`, `status`). |
| | `library_db.py` | The policy library in the main database: versions, clauses, definitions, vectors. |
| | `policy_ingest.py` | Adds, replaces or retires a policy, with its outbox entry, in one transaction. |
| | `db_import.py` | Moves the file storage into an empty main database, once. |
| **Tests and experiments** | `eval_search.py` | Measures search on the hand-labelled questions (free). |
| | `eval_verdict.py` | Scores verdicts on the 33 labelled items (billed; `--dry-run` estimates first). |
| | `search_parity.py` | Checks the database search returns what the file search does. |
| | `legalbench_rag.py`, `legalbench_pg.py` | Measure the search on the outside benchmark LegalBench-RAG, in Python and in Postgres. |
| | `make_windows.py` | Builds the overlapping-window pieces that lost to small pieces (EXPERIMENTS 3.12). |
| | `show_prompts.py` | Shows the exact requests for chosen items, without sending anything. |
| | `audit_pack.py` | Builds the review pack for the independent check of the labels. |
| **Review pages and exports** | `questionnaire_page.py`, `review_page.py`, `rules_page.py` | Build stand-alone HTML pages of the answers, the verdict test and the extracted rules, for reading outside the app. |
| | `word_doc.py` | A small Word (.docx) writer for the rules export. |

### `data/`: what each folder holds

| Folder | What it holds |
|---|---|
| `data/policies/` | The split library: policy records, clauses, definitions, tables, and the split report. |
| `data/index/` | The search indexes as files: vectors and keyword counts. |
| `data/apl/` | APL 25-008 as read, and the passage for each question. |
| `data/questionnaire/` | The questions, the answers from each full run, and their review pages. |
| `data/ecm/` | The ECM Guide as read, its updated parts, the rules per part, the checks and the gap list. |
| `data/eval/` | The hand-labelled test sets and the verdict test results. |
| `data/llm/` | `ledger.jsonl`, every billed call and its cost; `responses/`, every saved response, so a repeated request is free. |
| `data/app/` | The app's saved work when it runs on files: the library, questionnaires and guides. |