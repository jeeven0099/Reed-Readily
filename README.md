# Readily Module: Reed Readily

Reed Readily is a compliance assistant for **Alex**, a compliance analyst at CalOptima Health (a Medi-Cal managed care plan). Reed reads the plan's Policies and Procedures (P&Ps) and does two jobs:

| Job | Input | What Reed produces |
|---|---|---|
| **Questionnaire** | A DHCS regulatory questionnaire (the default is the 64-question hospice questionnaire written from APL 25-008) | For each question: Yes/No, a verdict, the policy quotes with page numbers, and a short explanation. Alex reviews each answer, and the app fills in the form. |
| **Guide updates** | A DHCS policy guide (the default is the ECM Policy Guide, "Updated January 2026") | The guide's new rules, each checked against the P&Ps. Alex sees only the gaps and conflicts. |

Reed runs on Anthropic's API in two tiers: Sonnet 5.5 gives the verdicts and Haiku 5.5 splits each question into its parts. Everything else runs locally and is free: reading the PDFs, splitting them, building the search indexes, searching, and checking quotes.

**Live app:** https://gven99-reed-readily.hf.space

### Documentation

| Document | What it covers |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the whole system is built and what each part does: ingest, search, verdicts, the Guide-updates job, the app's four tabs, cost control, deployment, security, and the main and vector databases |
| [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md) | Every variation tried, on every test set, with its numbers and the decision taken |
| [docs/FUTURE_WORK.md](docs/FUTURE_WORK.md) | What comes next, and the evidence behind each item |
| [docs/WORK_JOURNAL.md](docs/WORK_JOURNAL.md) | The build timeline, Thursday morning to Saturday evening |
| [docs/design.md](docs/design.md) | Platform design notes: data model and continuous use |
| This README | The step-by-step reference: commands, settings, file map |

---

## 1. The pipeline at a glance

```
P&P PDFs ──► split_policies.py ──► clauses + policy records + definitions (own + AA.1000 glossary)
                                          │
                                          ▼
                                   build_index.py ──► meaning index (bge-large) + keyword index (BM25)
                                          │
Questionnaire PDF ─► parse_questionnaire.py ─► questions.json
APL PDF ──────────► apl.py ─────────────────► the APL passage behind each question
                    split_query.py (Haiku) ─► each question split into parts with roles
                                          │
                                          ▼
                    search.py ──► top 8 clauses + neighbours + whole items + Policy↔Procedure link
                                          │
                                          ▼
                    verdict.py (Sonnet) ──► one status per part, with quotes ──► code checks the quotes
                                          │                                     and works out the verdict
                                          ▼
                    run_questionnaire.py ─► data/questionnaire/answers.sonnet-5-5.json
                                          │
                                          ▼
                    app/ (Questionnaire tab) ─► Alex reviews ─► form PDF, manager email draft, journal
```

The Guide-updates job uses the same search and verdict steps. Only its input differs: rules extracted from the guide instead of questionnaire questions (section 9).

---

## 2. Step 1: Ingesting the policies (`readily/split_policies.py`)

```
python -I readily/split_policies.py --src "../Public Policies" --out data/policies [--scope medi-cal|all] [--show GG.1503]
```

The splitter reads each P&P PDF with PyMuPDF. It splits by **layout** (position, indentation and bold text), not by an LLM, so it is free and gives the same result every time.

### Rules

| Rule | Detail |
|---|---|
| **Medi-Cal only** | Each P&P has checkboxes for Medi-Cal, OneCare, PACE and Administrative (☒/☐). Only policies with **Medi-Cal** ticked are kept (`--scope medi-cal`, the default). `--scope all` keeps everything, for a deeper sweep later. |
| **Sections** | Sections are bold roman-numeral headings at the left margin (`I. PURPOSE`, `II. POLICY`, `III. PROCEDURE`, `IV. ATTACHMENTS`, ...). Only **POLICY** and **PROCEDURE** are cut into searchable clauses. DEFINITIONS go to the definitions file. PURPOSE, references and revision history are kept on the policy record. |
| **Clause depth** | Depth comes from indentation: `A.` at x≈90, `1.` at ≈109, `a.` at ≈127, `i.` at ≈145. Markers within 6 pt count as the same level; a slightly misaligned marker still joins a level if it is that level's next marker (14 pt). |
| **Piece size** | A clause and its sub-clauses stay together as one piece up to **200 words** (`MAX_WORDS`). A longer clause is cut at its sub-clauses, at the lowest level that still reads as one rule. |
| **Lead-ins** | A short "...shall:" lead-in (≤15 words) is not a piece of its own. It is carried into each child's search text, so "a. within 5 days" still says *what* must happen within 5 days. |
| **Tables** | One table row = one clause (for example, one hospice level of care with its own notification rule). Rows shorter than 12 words (headers, wrapped cells) are not treated as rules; they join the next row. The table's cells are also kept as a grid, so the Policies tab can show it as a table. |
| **Pictures and diagrams** | Reed reads only the text. A P&P with a picture (an image at least 36 pt and 16 pixels each way, other than the page-1 logo) or a diagram (a solid drawn shape at least 20 pt each way, outside every ruled table) gets a warning naming the pages, so Alex checks them in the PDF. The rule was set on all 373 CalOptima PDFs, and it flags none of them: their only images are the logo and 1-pixel-tall invisible stamps, and their only large shapes outside tables are half see-through "DRAFT" watermarks. |
| **Labels** | Every clause gets its outline label, e.g. `GG.1503:III.A.1.a`, plus its page numbers. Citations use these. |
| **Context text** | The text that gets embedded is: `policy number – title`, the section name, the parent clauses' lead-ins, then the clause itself. A clause never loses track of what it belongs to. |
| **References** | Other policies (`GG.1508`) and APLs (`APL 25-008`) named in a clause are recorded for each clause. |

### Outputs (`data/policies/`)

| File | Contents |
|---|---|
| `chunks.jsonl` | One line per clause: id, policy, section, label, pages, text, context_text, policies cited. Currently **7,755 clauses**. |
| `policies.jsonl` | One line per policy: id, title, dates, programs, purpose, headings, references, revision history. Currently **251 Medi-Cal policies**. |
| `definitions.jsonl` | Every defined term with its definition and the policies and pages that define it (each P&P's own DEFINITIONS section, plus the AA.1000 Glossary of Terms). |
| `split_report.json` | What was skipped or looked odd, for checking. |
| `tables.json` | Each table's cells as the PDF lays them out, and which rows each search piece holds (with a fingerprint of the piece's text). Display only: search never reads it. |

---

## 3. Step 2: Defined terms (`readily/defined_terms.py`)

P&Ps use capitalised defined terms ("Member", "Hospice Care", "Long-Term Care (LTC)"). Their meaning decides many answers, so **Reed is always given the definition of every defined term in the clauses it reads and in the question.**

| Rule | Detail |
|---|---|
| Where a definition comes from | The clause's **own policy** first. If that policy does not define the term, the plan's **Medi-Cal Glossary of Terms (AA.1000)**. |
| Same term, both places | The policy's own definition wins ("Member" defined in GG.1503 is used instead of the glossary's "Member (Global)"). |
| Matching | Case-sensitive for one-word terms, so "state" is not "State". Plurals count. Longer terms are matched first, so "Network" inside "Health Network" does not count separately. |
| Acronyms | A bare acronym ("DHCS") counts only when the term is written as "Name (ACR)". If several terms share the acronym, the shortest one is used. |
| Qualifiers | A qualifier in the term is kept: "Assignment (Pharmacy)" does not match every "Assignment". |
| Citation | A definition is part of the policy, so Reed may cite it like a clause, with its policy and page. |
| Cap | At most 60 definitions per question (typically 15–30). Terms that appear in the question come first. |

**Definitions in the search text (tested, switched off).** `build_index.py --defs` adds each clause's definitions to the text that is searched, so meaning search and keyword search have more to go on than the clause alone. Terms used in more than 10% of clauses (Member, Provider, Health Network, DHCS) are left out, because they would match everything. It was tested and is **off**: across the 47 labelled test questions, Reed would read the right clause for 43 with definitions in the search text, against 45 without. It ranked ECM clauses higher but hospice clauses lower; long, shared definitions make many clauses look alike. Reed is still always shown the definitions when deciding.

---

## 4. Step 3: Building the search indexes (`readily/build_index.py`)

```
python readily/build_index.py --data data/policies --out data/index [--defs] [--definitions-only]
```

`--defs` and `--definitions-only` build the two switched-off definition experiments (section 5, "Tried and switched off"). `--definitions-only` builds a separate index of the definitions alone in `data/index/defs/` and leaves the clause index untouched.

| Index | What it is |
|---|---|
| **Meaning** | Each clause's context text embedded with **BAAI/bge-large-en-v1.5** (1,024 dimensions, up to 512 tokens), stored as unit vectors in `chunk_emb.npy`. |
| **Keyword** | BM25 (`bm25s`) over the same text. Words are normalised first (`textnorm.py`): numbers written as words become digits ("five (5)" → 5) and words are stemmed (Snowball). |
| **Policy summaries** | One vector and one keyword entry per policy (title, purpose, headings), so a question can also match the right *policy* as a whole. |

Rebuilding is cheap: vectors are reused for any clause whose text has not changed (matched by hash). `meta.json` records a hash of the inputs, and search refuses to run on an index that no longer matches the clauses.

---

## 5. Step 4: Search (`readily/search.py`)

For each question, search returns the clauses Reed will read. Search is **exact**: the question is compared with all 7,755 clause vectors. That is fast at this size and never misses a clause the way an approximate index (HNSW) can.

### Ranking

| Step | Rule | Setting |
|---|---|---|
| Plan name | "the MCP" / "MCPs" in the question is rewritten to "CalOptima Health", since the policies use the plan's name. Phrases about other plans ("the previous MCP", "another MCP") are left alone. | `_MCP`, `OTHER_PLAN` |
| Meaning rank | Every clause is ranked by cosine similarity to the question. | |
| Keyword rank | Every clause is ranked by BM25. | weight **0.5** |
| Policy rank | Each clause also gets its policy's rank against the question. | weight **0.5** |
| Fusion | The three ranks are combined with Reciprocal Rank Fusion (each list adds weight / (60 + rank)). Ranks below 200 add nothing. | `RRF_K = 60`, `DEPTH = 200` |
| Top 8 | The 8 best clauses. | `k = 8` |

### What Reed reads around the top 8

| Addition | Rule | Setting |
|---|---|---|
| **Neighbours** | The clause just before and just after each top clause, in the same section, if it also ranks in the top 50. | at most 4 added |
| **Whole items** | If a found clause belongs to a lettered item (e.g. `II.F`) of **≤400 words**, Reed reads the whole item, with all its sub-items, lists and tables. Then a "...; and" list is never read half-way through. Longer items give the found sub-item plus its lead-in and nearby sub-items. | `READ_WHOLE_WORDS = 400` |
| **Policy ↔ Procedure link** | A P&P states a duty in Section II (Policy) and how it is carried out in Section III (Procedure). If a found clause points to "Section III.F", that item is added whatever its rank. Otherwise, the best-matching item from the other section of the same policy is added if it ranks in the top 100. | at most 4 added |
| **Second look** | If Reed answers "not covered" but says a shown clause points elsewhere for the detail ("in accordance with GG.1508"), that policy is searched on its own and its best 3 clauses are shown in a second request. | at most 2 policies |

### Tried and switched off

Each of these was measured on the test sets (section 10) and did not earn its place:

| Option | Why it is off |
|---|---|
| Reranker (bge-reranker-large, bge-reranker-v2-m3) | Did not improve on the hybrid ranking with neighbours, whole items and link, and was slower. |
| Overlapping windows (400 words, 200 overlap) as search units (`make_windows.py`) | Whole items found by small pieces did as well. |
| Following every cited policy | Added many clauses Reed did not need. The second look does this only when Reed asks for a policy. |
| Definitions added to the search text (`--defs`) | Reed would read the right clause for 43 of 47 test questions, against 45 without (section 3). |
| Definitions as their own search items (`--search-defs`, index in `data/index/defs/`) | Similarity scores sit in a narrow band (0.65–0.85), so no cut-off separates useful definitions from noise. At 0.78 it adds 11 definitions to 9 of the 64 questions, and about half are off-topic ("Payment", "NPI"). The definitions that decide answers (Terminally Ill, Physician Services, Hospice Care) were already attached through the clauses. |
| Searching each question part separately | The parts are still used, but as elements for the verdict (step 6), not as separate searches. |

---

## 6. Step 5: Preparing the questionnaire

```
python -I readily/parse_questionnaire.py "../Regulatory Questionnaire.pdf" data/questionnaire/questions.json
python -I readily/apl.py "../APL 25-008/APL25-008.pdf"
python readily/split_query.py --roles --set ...      # Haiku, about $0.02 for all questions, saved once
```

| Step | What it does | Cost |
|---|---|---|
| **Parse** | Reads the questionnaire PDF: question number, text, and the APL pages it references. | free |
| **APL passage** | Finds the APL 25-008 sentences each question was written from, with the section heading and any list the question refers to ("the listed hospice services"). This explains the question; it is never judged as extra demands. | free |
| **Parts with roles** | Haiku splits each question into its separate demands, once, and the result is saved so every re-run judges the same parts. Each part has a role: **demand** (the policy must say it), **detail of N** (a specific of part N, such as a time limit, judged on its own) or **follows from N** (a restatement such as "therefore, MCPs follow the same standard", met when part N is met). | about $0.02 total |

---

## 7. Step 6: The verdict (`readily/verdict.py`, `readily/prompts/verdict_system.md`)

Sonnet 5.5 receives the question, its parts, the APL passage, the clauses found (with ids, titles and pages) and the definitions. It returns structured JSON: one status per part, with a quote and clause id for each.

### Status of each part

| Status | Meaning |
|---|---|
| **met** | A clause states the same obligation. The wording may differ if the meaning is the same: a defined term, abbreviation, form name or billing code that stands for the same thing ("by the next business day" meets "within one working day"). A stricter standard *on the plan* than required is met. |
| **conflict** | A clause covers the same thing but sets a **weaker** standard (14 days where 5 are required; "may" where "must" is required; a narrower group of members). A stricter condition on members or providers also counts as a conflict: both of two conditions required where either one is enough ("and" where the requirement says "or"). |
| **not_met** | No clause states it. Mentioning the topic, stating a purpose, or only pointing to another policy does not count. |

### Rules Reed follows

| Rule | Example |
|---|---|
| Judge what the plan must do, not the words around it | A reason in the question ("to prevent delays") or the law behind it ("under W&I Code 14197") does not have to appear in the policy. |
| The same duty stated the other way round counts | "shall authorize ECM for Members who meet a Population of Focus" meets "must not deny ECM to ...". |
| Permissions cannot conflict | "MCPs *may* extend by 14 days" obliges nothing, so it is met or not met, never a conflict. |
| Lists must be complete | "The following services" is met only if every item is stated. Items joined by "and" all apply; items joined by "or" are alternatives. |
| General clauses count, with a flag | "All Members" or "any out-of-network Provider" covers hospice too. The part is met with `general = true`, and the note says hospice is not named. Every other detail must still be stated. |
| Other programs don't count | A clause only for OneCare, Medicare or PACE members does not meet a Medi-Cal requirement. |
| Strict on substance | A wrong "covered" is the costliest mistake: Alex would submit a citation the regulator rejects. When in doubt, the part is not_met and the note explains why. |

### Checks done in code, not by the model

| Check | What happens |
|---|---|
| **Quote check** | Every quote must appear word for word in the clause or definition it cites (spacing and punctuation are normalised). If it doesn't, the part is turned to not_met and noted "quote not found". |
| **Page tracing** | When Reed read a whole item, the quote is traced to the exact sub-item and page it comes from. |
| **Follows-from** | A "follows from N" part is set to met with part N's citation when part N is met. |
| **Overall verdict** | Worked out from the parts, not taken from the model: **covered** = every part met; **conflict** = any part in conflict; **partial** = some met, none in conflict; **not_covered** = none met. **Yes** on the form only when covered. |

### Current result on the 64 hospice questions

| Run | Covered | Partial | Conflict | Not covered | Hand-labelled questions right (of 17) | Cost |
|---|---|---|---|---|---|---|
| Before glossary definitions | 8 | 21 | 8 | 27 | 14 | $1.33 |
| **With glossary definitions (current)** | **7** | **21** | **8** | **28** | **15** | **$2.10** |

Both runs: no quote failed the check, and no wrongly "covered" answer among the labelled questions. Seven verdicts changed between the runs (Q4, Q20, Q23, Q36, Q47, Q48, Q53). The earlier answers are kept in `data/questionnaire/answers.sonnet-5-5.before_glossary.json`.

A full run cost about **$1.30** on Sonnet 5.5 before glossary definitions were added; with them, a full run cost **$2.10**. Re-runs of unchanged questions are free (cached; section 11).

---

## 8. Step 7: Alex's review (app, Questionnaire tab)

| Feature | Behaviour |
|---|---|
| Each question card | Yes/No, verdict badge, Reed's explanation in its own box, **Reed's thought process** (one line per part with its status and note), and dropdowns for the **Citations** and the other **Clauses Reed saw**. |
| Choosing citations | Reed's citations are pre-selected. Alex can add or remove any clause she saw. |
| Open in full P&P | Every clause Reed saw, and every clause in the thought process, has an **Open in full P&P** link. It opens the Policies tab at that clause, marked in yellow, with the rest of the policy around it. A heading that the library splits into parts (III.B → III.B.1, III.B.2 …) marks all its parts. A **Back to questionnaire** bar stays at the top and returns to the same question, scroll position and ticks. Guide check cards have the same link, with **Back to Guide check**. |
| Accept / change | Alex accepts Reed's verdict or changes it. Every click is saved to her **Profile** journal. |
| Form fill | When every question is approved, the app fills the questionnaire form (Yes/No + citations) and offers it as a PDF and CSV. |
| Manager email | The app **drafts** an email listing the questions the policies do not cover. Alex copies it into her own email. The app never sends email. |
| New questionnaires | Alex can upload a new questionnaire or type her own questions. Answering them is billed, so the app shows an estimate first. Reading an upload is free and is done in a staging folder: a file that cannot be read (not a questionnaire, a scan with no text, a damaged or locked PDF, questions out of order, a question that starts with a word the reader does not know, or an APL other than the one the questions cite) is refused with the reason in plain words, and nothing is added. An APL that matches fewer than half its questions is accepted with a warning. |
| Passcode | Anything billed or saved requires the passcode (`APP_PASSCODE`). |

---

## 9. The Guide-updates job (`readily/guide_update.py`, Guide updates tab)

| Step | What happens | Cost |
|---|---|---|
| 0. Read the guide | `guide_structure.py` reads the PDF by its formatting (bold 20 / 16 / 14 pt headings, lists, tables, footnotes, "Updated January 2026" markers). Every sentence gets a stable id such as `p101.s03`. | free |
| 1. Choose parts | **Updated markers only** (parts marked "Updated January 2026"), **full sweep** (the whole guide), or **sections Alex ticks**. `guide_parts.py` / `guide_register.py` list the sentence ids in each chosen part. | free |
| 2. Extract rules | One model call per part turns the guide text into rules, each with its strength, actor, obligation, a yes/no question for the P&Ps, and the sentence ids it came from. | billed, small |
| 2a. Check the extraction | Every sentence in the part must be used by a rule or explicitly ruled out with a reason (heading, background...). `rule_checks.py` checks that every number, unit and month in a rule appears in its source sentences ("5 calendar days" vs "five (5) working days"). A rule that fails is flagged for Alex. | free |
| 3. Check rules | Each rule goes through the same search + verdict as a question, with the same definitions (P&P's own, else the AA.1000 glossary). A rule already checked is skipped unless the rule or a policy it relied on has changed. | billed, about $0.035 per rule |
| 4. Gaps | `gaps.py` shows only what is not covered, grouped by tier, conflicts first. Alex accepts or changes each, and the decisions go to her journal. Export as CSV. | free |

### Tiers

Each rule's strength puts it in a tier, which decides how a gap is shown:

| Tier | Strengths | If the P&Ps don't have it |
|---|---|---|
| **Gap** | must, must not, expected, right, change | Out of compliance |
| **Recommended** | should, may | Shown as "not adopted", not a violation |
| **Context** | scope, exempt | Limits on other rules; shown for information, not checked |

### Current result: ECM Policy Guide, "Updated January 2026" parts

132 rules were extracted from the updated parts: 70 gap tier, 51 recommended, 11 context. The 121 gap and recommended rules were checked with glossary definitions; the run cost $4.22.

| Tier | Covered | Partial | Conflict | Not covered | Shown to Alex |
|---|---|---|---|---|---|
| Gap (70) | 28 | 6 | 3 | 33 | **42 gaps** |
| Recommended (51) | 8 | 4 | 0 | 39 | 43 not adopted |

Before glossary definitions were added, the gap tier was 26 / 8 / 2 / 34 (44 gaps). Five verdicts changed. The results before the glossary are kept in `data/app/guides/ecm-2026-01/checks.before_glossary.json`.

## 10. Policies tab (`readily/policies_app.py`)

Alex can add, replace or retire a P&P. A new PDF is split (section 2) and previewed first. Only new clause texts are embedded, so it is local and free. The new library replaces the old one in one step, and every change is logged in `library/changes.jsonl`.

On Postgres (section 13) the library is the main database (`readily/policy_ingest.py`, `readily/library_db.py`): the new version, its clauses and glossary, a journal entry and an outbox entry for the vector database are written in one transaction, and old versions are kept for the answers that cite them. Answers citing a clause whose wording did not change move to the new version; the others are flagged for a recheck. The page then updates the vector database at once; if that fails, a background worker retries every 60 seconds (longer after repeated failures, up to 30 minutes), and the tab shows how many changes are waiting.

Tables are shown as tables: column headings, then the rows, with a darker line between the groups of rows that are searched as one piece. A link to one of those pieces ("Open in full P&P") marks its rows. A grid is shown only while its pieces' text still matches the library; otherwise the rows are shown as text, one piece each, as before.

---

## 11. Testing

| Test set | What it measures | Command |
|---|---|---|
| `data/eval/hospice_retrieval.json` | Hospice questions with the clauses that answer them, labelled by hand | `eval_search.py` (free) |
| `data/eval/ecm_retrieval.json` | ECM requirements with their answering clauses | `eval_search.py` (free) |
| `data/eval/paraphrase_retrieval.json` | The same requirements reworded by another model, to test that search finds meaning and not just matching words | `eval_search.py` (free) |
| `data/eval/verdict_labels.json` | 34 items with the expected verdict: 33 checked by a second model, plus H54, added by hand (see below) | `eval_verdict.py` (billed, about $1.00 on Sonnet) |

```
python readily/eval_search.py --set data/eval/hospice_retrieval.json --set data/eval/ecm_retrieval.json \
       --set data/eval/paraphrase_retrieval.json --modes +nbrs+whole+link [--index data/index.defs]
python readily/eval_verdict.py --dry-run            # builds every request and estimates the cost; sends nothing
python readily/eval_verdict.py --model sonnet-5-5   # billed; results in data/eval/verdict_results.sonnet-5-5.json
```

`eval_search.py` reports, per search setting, how often the right clause is in the top 1 / 3 / 8, whether it is among what Reed reads, and the mean reciprocal rank.

**Current verdict result** (Sonnet 5.5, whole items and Policy ↔ Procedure link, $1.03): 30 of 33 right (29 exact, 1 acceptable), no false "covered", the one labelled conflict caught, no rejected quotes. The three misses:

| Item | Expected | Got | Why |
|---|---|---|---|
| A17 | covered | partial | GG.1354 III.B.2 does not list "First 5" program data. Reed looks right; the label probably needs changing. |
| H55 | covered | not covered | The stored part asks the P&P to *state* the Medi-Cal fee-for-service rule. GG.1503 follows it but does not state it, so the split is the problem, not the verdict. |
| H20 | partial | not covered | A real miss. |

Before Reed read whole items and links, the same test gave 26 of 33 (22 exact). Most of the gain came from reading whole items, not from the prompt.

**Q54 and the "stricter" rule.** Q54 asks whether Code 0657 may be billed for *immediate need **or** missing special skills*. GG.1503 II.K requires both ("Immediate need; and …"), so hospices can bill in fewer cases than the APL allows: a conflict. Two runs over the same clauses gave two answers (conflict, then covered), because the strict instructions said only "a stricter standard is met". The rule now judges "stricter" by its effect, taken from the lenient experiment below: stricter on the plan is met, stricter on members or providers is a conflict. Q54 was added to the test as H54 (expected conflict). Re-running Q53 and Q54 ($0.08) gave Q54 conflict (right) and moved Q53 from conflict to partial (both "No"; GG.1503 is silent on the employed-or-arranged physician condition, which is not met rather than a conflict). The 33-item result above was measured before this change. None of those 33 answers relied on the rule (checked by searching their reasoning), and the next full run re-checks them.

### Tried: a lenient verdict mode (kept as an experiment)

`readily/prompts/verdict_system_lenient.md`, run with `eval_verdict.py --mode lenient`. The app does not use it.

| What changes | Strict (in use) | Lenient (experiment) |
|---|---|---|
| Evidence per element | 1 quote | Up to 3 quotes, each checked word for word |
| Which clauses may be combined | — | Only related ones, checked in code: the same policy, the AA.1000 glossary, a policy a cited clause names by number, or the same program (e.g. two ECM policies). Anything else counts as not met and is flagged "combined from unrelated policies". A detail element's citation must also be related to its parent's. |
| Split check | — | Reed reports when the stored elements change the requirement's meaning (for example, alternatives joined by "or" split into separate demands). The "follows" rule is then turned off. |
| "Stricter" | Judged by effect since Q54 (above); a stricter standard was simply met before | Judged by effect: stricter on the plan is met; stricter on members or providers (an extra condition, "and" for "or") is a conflict |

Result on the same 33 items, same evidence:

| | Strict | Lenient |
|---|---|---|
| Right (exact or acceptable) | **30/33** | 29/33 |
| False "covered" | 0 | 0 |
| Rejected quotes | 0 | 1 |
| Cost | $1.03 | $1.30 |

The two modes agreed on 30 of 33. Where they disagreed (H1, H47, A38), strict was right or acceptable each time. Lenient turned H1 from right to wrong. On H47 the relatedness rule blocked FF.2003 + GG.1503 although FF.2003 alone was enough, because Reed had added a supporting quote. The rule also worked as meant: Reed declined to combine an unrelated GG.1667 clause in A17. Lenient is kept off because it costs more and is no more accurate; strict is what the app uses. Results: `data/eval/verdict_results.sonnet-5-5.lenient.json`.

### Unit tests and CI (free, no API key)

The parts that decide without a model have unit tests in `tests/`:

| Test file | What it pins down |
|---|---|
| `test_verdict.py` | The verdict rule (covered / partial / not covered / conflict) and the quote check: a quote must be in the cited clause, a sub-item, the parent heading or a definition, or the element is downgraded |
| `test_rule_checks.py` | The numbers-and-units check: "5 calendar days" is not "5 working days", and every number, month and unit must be in the cited sentences |
| `test_defined_terms.py` | Which definitions Reed is given: the policy's own first, then the AA.1000 glossary; plurals, qualifiers, acronyms |
| `test_textnorm.py` | Word normalisation for keyword search: number words, stems, ids such as GG.1503 and APL 25-008 |
| `test_split_gg1503.py` | Splitting one real policy (GG.1503): header, outline ids, the level-of-care table and definitions, compared with the committed `chunks.jsonl` |
| `test_questionnaire_upload.py` | Uploads made from small generated PDFs: a good one is added; each kind of bad file (not a questionnaire, no text, damaged, a missing or merged question, a wrong or different APL) is refused with a plain reason and leaves nothing behind; a weakly matching APL gives a warning |
| `test_persist.py` | Saving to the private dataset, with a stand-in for Hugging Face (no network): off unless configured, needs a token, refuses a public dataset, keeps saving off if the restore fails, and saves exactly Alex's work and Reed's cache (not staging, temporary folders or `*.tmp` files) |
| `test_index_inputs.py` | The committed search indexes match the committed policy files on any machine (the input hash ignores Windows/Linux line endings), and the Docker image bakes in the same search model the index was built with |
| `test_verdict_lenient.py` | The lenient experiment's checks: several quotes all verified, unrelated policies never combined into "met", related ones (same policy, glossary, named by number, same program) allowed |
| `test_db_schema.py` | The migrations: they apply in order, an edited applied file is refused, the journal and spend record refuse updates and deletes, a changed answer is journaled by the database, rechecks are flagged only for changed clauses |
| `test_library_db.py`, `test_policy_ingest.py` | The policy library in the main database: loading it gives exactly what the files held; adding, replacing and retiring a policy |
| `test_search_db.py`, `test_search_pg.py` | The vector database: a rebuild indexes exactly the current library, the outbox is applied once, `check` finds a difference; search over the databases ranks as search over the files |
| `test_answers_pg.py` | Questionnaires on Postgres: each question a row with Reed's answer in its columns, one row per part and per clause Reed read, Alex's decisions journaled by the database |
| `test_policies_app_pg.py` | The Policies tab on Postgres: browsing, replacing and retiring a policy updates main and the vector database; a failed update waits in the outbox and the worker applies it later |

The database tests need a throwaway Postgres with pgvector, named by `READILY_TEST_DSN` (never the live database); each test builds its own scratch schemas. Without it they are skipped. CI runs them against a `pgvector/pgvector:pg16` service.

These tests found one bug, since fixed: number words outside a short fixed list were read wrongly, so "seventy-two (72) hours" became "70-72" and "three hundred sixty-five (365)" became "3 100 60-365", and a keyword search for 72 or 365 missed them (272 of 7,755 policy pieces). After the fix the search test gave the same rank for every labelled question on all three sets; of the 64 questionnaire questions, 57 send Reed exactly the same request as before, 4 see the same clauses in a different order, and 3 swap one clause that was not cited.

```
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m pytest          # unit tests
.venv/Scripts/python.exe -m ruff check .    # lint
npm ci && npm run typecheck                 # TypeScript check of app/static/*.js
```

`.github/workflows/ci.yml` runs all three on every push and pull request. On `main` it then builds the app's Docker image, smoke-tests it (`deploy/smoke_test.sh`: the page, the read-only API, the health check, the passcode lock and a real search with the network address blocked, which proves the model loads from the image) and deploys it (section 13). The front end is plain JavaScript with no build step; `tsconfig.json` has TypeScript check it as it is (`checkJs`), using the three.js r187 types for the 3D figure.

---

## 12. Cost control (`readily/llm.py`)

`llm.py` is the only file that calls the model.

| Feature | Detail |
|---|---|
| Structured output | Every call uses a JSON schema, so answers always parse. |
| Prompt caching | The long system instructions are cached, so later calls read them at a tenth of the price. |
| Response cache | Every response is saved under a hash of its request (`data/llm/responses`; on Postgres the `llm_responses` table). Repeating the same request costs nothing. |
| Ledger | Every billed call is logged with tokens and dollars in `data/llm/ledger.jsonl`; on Postgres in `llm_calls`, which refuses updates and deletes. |
| Estimates first | Billed scripts have `--dry-run`, and the app shows an estimate before running. |

| Model | Used for | Input / output per million tokens |
|---|---|---|
| Sonnet 5.5 | Verdicts, rule extraction | $2 / $10 (cached input $0.10) |
| Haiku 5.5 | Splitting questions into parts | the cheapest tier |

---

## 13. Running it

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Create `.env` in this folder (it is git-ignored):

```
API_KEY=...          # Anthropic API key (ANTHROPIC_API_KEY also works)
APP_PASSCODE=...     # passcode for billed or saving actions in the app
```

Build the data, then start the app:

```
python -I readily/split_policies.py --src "../Public Policies" --out data/policies
python readily/build_index.py --data data/policies --out data/index
python readily/run_questionnaire.py --dry-run        # estimate
python readily/run_questionnaire.py                  # billed, about $2.10
python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000. The app keeps its own data in `READILY_DATA` (default `data/app`). On first start it copies the built policies and index into its library.

### Live deployment (Hugging Face Space)

The code lives on GitHub; the running app is a Docker Space on Hugging Face (free CPU hardware, 16 GB memory, enough for the search model). GitHub Pages cannot host it: it serves static files only, with no server for search, no secret for the API key and nowhere to save Alex's work.

| Step | Where | What happens |
|---|---|---|
| 1. Checks | GitHub Actions, every push | Unit tests, lint, TypeScript check |
| 2. Image | GitHub Actions, `main` only, after 1 passes | `docker build` with the same `Dockerfile` the Space uses, then `deploy/smoke_test.sh` |
| 3. Deploy | GitHub Actions, `main` only, after 2 passes | The committed files are uploaded to the Space (`hf upload`); the Space rebuilds and restarts |

The image installs the pinned `requirements.txt` (CPU-only torch) and bakes in the search model, so a cold start does not download it. Secrets never enter the image or the repository: the Space reads them from its settings at run time.

One-time setup (done by the account owner):

1. On Hugging Face, create a Space with the **Docker** SDK (blank template, CPU basic), for example `<user>/reed-readily`. Creating a Docker Space needs a PRO account; the CPU hardware itself is free.
2. Create a **private** dataset for saved work, for example `<user>/reed-readily-data` (New → Dataset → Private). It can stay empty.
3. Create a fine-grained Hugging Face access token with write access to that Space and that dataset.
4. In the Space's **Settings → Variables and secrets**, add the secrets `ANTHROPIC_API_KEY`, `APP_PASSCODE`, `DATABASE_URL`, `HF_TOKEN` (the token) and `READILY_SYNC_REPO` (`<user>/reed-readily-data`). `DATABASE_URL` is the Supabase project's **Session pooler** address (not the transaction pooler on port 6543: the vector database's worker holds a lock for its session). Add `SEARCH_DATABASE_URL` only if the vector database is in another database. Without the first two, the app still opens, read-only. Without `DATABASE_URL` it runs on files. Without the last two, uploaded PDFs (and, on files, all saved work) are forgotten on restart. Times are shown in US Central time (`TZ=America/Chicago` in the `Dockerfile`); a Space variable `TZ` changes the zone, for example to `America/Los_Angeles`. Stored times keep their zone, so only the display changes.
5. On GitHub, **Settings → Secrets and variables → Actions**: add the secret `HF_TOKEN` (the same token) and the variable `HF_SPACE` (`<user>/reed-readily`). Until `HF_SPACE` is set, the deploy step is skipped.
6. Push to `main`, or run the CI workflow by hand (**Actions → CI → Run workflow**).

#### Saved work survives restarts

On Postgres, Alex's and Reed's work is in the main database and survives restarts as it is; the private dataset keeps only the uploaded PDFs (policy PDFs and questionnaire forms), in the way described below. On files, the dataset keeps everything:

The Space's own disk is wiped whenever it restarts or is redeployed. Alex's saved work (decisions, rule edits, uploaded policies and the rebuilt index, answers, the journal) and Reed's response cache and spend ledger are therefore copied to the private dataset (`readily/persist.py`, using the Hugging Face library's scheduled folder upload):

| When | What happens |
|---|---|
| Start | The saved copy is downloaded over `data/app` and `data/llm` before the app reads them. The saved copy wins over the files that came with the code. |
| Every 2 minutes | Files that changed are uploaded as one commit. Nothing changed, nothing is sent. |
| Shutdown | One last upload. A hard crash loses at most the last 2 minutes. |

Safeguards: if the download fails, saving stays off for that run, so the starting files are never uploaded over the saved ones. A dataset that is not private is refused. Nothing is deleted on the dataset, and every upload is a commit, so any earlier state can be restored from the dataset's history. `GET /api/health` shows whether saving is on and when the last save happened, never the dataset name or error text (those go to the Space's log).

One consequence: once something is saved, a newer committed copy of the same file (for example a fresh questionnaire run made on a laptop and pushed) does not replace it on the live site. To start the live site again from the committed data, delete the `app/` and `llm/` folders in the dataset (or point `READILY_SYNC_REPO` at a new private dataset) and restart the Space. Runs made on the live site itself are saved as usual.

This is the file version of persistence, for one analyst. Several analysts working at once use the database version below.

### Running on Postgres

With `DATABASE_URL` set, the app keeps everything in Postgres: the main database (schema `readily`, the source of truth) and the vector database (schema `search`, which search ranks in and which is rebuilt from the main one). Both can live in one database. How it is built: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) section 13.

Postgres 14 or later with the pgvector extension (Supabase has it). Set up once, in order:

```
python readily/db.py migrate main          # db/main/0001-0005: tables, triggers
python readily/db.py migrate search        # db/search/0001-0002: the vector database
python readily/db.py status main           # applied and pending migrations
python readily/db_import.py --app data/app --apl data/apl --pdfs "../Public Policies" --docs .. --tz America/Chicago
python readily/search_db.py rebuild        # index every current policy (local embedding, free)
python readily/search_db.py check          # "check: main and search agree"
```

Each command reads `DATABASE_URL` (and `SEARCH_DATABASE_URL`, else the same database), or takes `--dsn`; none prints the address. The import runs once, into a database that holds no documents yet, in one transaction. `--tz` names the zone the files' times were written in: a laptop's local zone, or UTC for files saved on the live site. A database on another machine is reached over TLS only.

After that the app keeps the vector database in step by itself (section 10). `search_db.py check` can be run at any time; it changes nothing. `search_db.py rebuild` indexes everything again. `python readily/search_parity.py --dsn "..."` compares search over the databases with search over the files for every request the app makes (no API calls).

#### Keeping the site awake

Free CPU Spaces sleep after a period without visitors, and the next visitor waits a minute or two while it starts again (restore and model load). `.github/workflows/keep_awake.yml` visits `/api/health` every 6 hours, which also makes it an uptime check: the run fails, and GitHub emails the repository owner, if the site does not answer within about 5 minutes. It costs nothing (no Reed calls) and is **off until turned on**:

| To | Do |
|---|---|
| Turn it on (for example while the company is reviewing) | GitHub → Settings → Secrets and variables → Actions → Variables: set `KEEP_AWAKE` to `true` |
| Turn it off | Set `KEEP_AWAKE` to `false`, or delete it |
| Check the site once, on or off | Actions → Keep awake → Run workflow |

It derives the address from `HF_SPACE` (`<user>/reed-readily` → `https://<user>-reed-readily.hf.space`); a `SPACE_URL` variable overrides it. GitHub pauses scheduled workflows in a repository with no activity for 60 days.

---

## 14. File map

| File | Role |
|---|---|
| `readily/split_policies.py` | PDF → clauses, policy records, definitions |
| `readily/defined_terms.py` | Finds the defined terms in a text: the policy's own definition, else the AA.1000 glossary |
| `readily/textnorm.py` | Word normalisation for keyword search |
| `readily/build_index.py` | Meaning and keyword indexes |
| `readily/make_windows.py` | Whole-item and window units (experiment, not default) |
| `readily/search.py` | Hybrid search, neighbours, whole items, link |
| `readily/parse_questionnaire.py` | Questionnaire PDF → questions.json |
| `readily/apl.py` | APL passage behind each question |
| `readily/split_query.py` | Question → parts with roles (Haiku) |
| `readily/verdict_prompt.py`, `readily/prompts/verdict_system.md` | What Reed is shown, and Reed's instructions |
| `readily/prompts/verdict_system_lenient.md` | Instructions for the lenient experiment (section 11); not used by the app |
| `readily/verdict.py` | Search → model → quote checks → verdict |
| `readily/run_questionnaire.py` | Answers a whole questionnaire |
| `readily/questionnaire_app.py` | Review, form fill, email draft, journal |
| `readily/guide_structure.py` | Guide PDF → headings, lists, tables, footnotes and sentence ids |
| `readily/ecm_updates.py` | The ECM Guide's "Updated January 2026" parts, with page ranges (checked by hand) |
| `readily/guide_parts.py`, `readily/guide_register.py` | Choose guide parts and list the sentence ids in each |
| `readily/extract_rules.py` | Guide part → rules (model), and the check that every sentence is accounted for |
| `readily/rule_checks.py` | Numbers, units and months in each rule must match its source sentences |
| `readily/guide_update.py`, `readily/run_ecm.py` | Check rules against the P&Ps (app and command line) |
| `readily/gaps.py` | Gap list by tier |
| `readily/policies_app.py` | Policy library: add, replace, retire |
| `readily/llm.py` | Model calls, caching, ledger |
| `readily/eval_search.py`, `readily/eval_verdict.py` | Tests |
| `readily/audit_pack.py` | Review pack of the verdict test for an independent checker |
| `readily/questionnaire_page.py`, `readily/review_page.py`, `readily/rules_page.py` | Standalone HTML review pages: questionnaire answers, verdict test, extracted ECM rules (free, read saved files only) |
| `readily/show_prompts.py` | Shows the exact requests that would be sent for chosen items, without sending anything |
| `app/server.py`, `app/static/` | The web app (FastAPI + plain JavaScript; Reed's 3D figure is `reed.js`) |
| `Dockerfile`, `.dockerignore` | The app image for the Hugging Face Space |
| `readily/persist.py` | Live site only: restores saved work from the private dataset at start and uploads changes every 2 minutes (on Postgres: the uploaded PDFs only) |
| `readily/db.py`, `db/main/*.sql`, `db/search/*.sql` | Database connections and numbered migrations: the main database (schema `readily`) and the vector database (schema `search`) |
| `readily/library_db.py`, `readily/policy_ingest.py` | The policy library in the main database: load it, add, replace or retire a policy |
| `readily/answers_db.py` | Questionnaires and guides in the main database: each question or rule a row, its parts and what Reed read in their own tables |
| `readily/search_db.py` | Fills the vector database from the main one, applies the outbox, checks the two agree |
| `readily/search_pg.py` | Search on Postgres: the vector database ranks, `search.py` does the rest |
| `readily/embedder.py` | The search model, in the app's process, with its vectors kept in the main database |
| `readily/db_import.py` | Moves the files into an empty main database, once |
| `readily/search_parity.py` | Compares search over the databases with search over the files, for every request the app makes |
| `.github/workflows/keep_awake.yml` | Visits the live site every 6 hours when `KEEP_AWAKE` is `true`; fails if it does not answer |
| `deploy/smoke_test.sh` | Starts the image and checks the page, the read-only API, the health check, the passcode lock and search |
| `deploy/space_header.md`, `deploy/space.gitattributes` | The Space's settings header (prepended to this README) and its large-file rules, used by the deploy job |
| `docs/design.md` | Platform design notes |
