# Work journal

This timeline runs from the first look at the data to the finished, deployed app: Thursday, Dec 10, 09:27 to Monday, Dec 14, 02:13 (CST). The app was first deployed on Saturday; on Sunday its search was tested on an outside benchmark, and the app moved onto Postgres (a main database and a vector database on Supabase). The assignment arrived on Wednesday evening around 22:00. I built the system with an AI coding assistant. Each entry gives what I asked or decided, and what came of it. Numbers come from the runs themselves; [EXPERIMENTS.md](EXPERIMENTS.md) has the full tables.

Three principles, set early, shaped the work:
- **"Do not use cheap options. It needs to be the best option."** (Thu 10:46) Accuracy comes first.
- **"I don't want to spend too much, I believe that is what they are grading on."** (Thu 15:04) Every billed run gets an estimate and my approval first.
- **"This is supposed to be a platform for Alex, so the system design should be built with the idea of Alex using it continuously."** (Fri 08:48)

---

## Thursday, December 10: understanding the data, extraction, splitting, search

### Morning: learning the dataset

| Time | What I asked or decided | Outcome |
|---|---|---|
| 09:27 | Read the take-home brief and the Drive folder. | The inputs: the ECM Policy Guide (145 pages), the hospice questionnaire (64 questions), and 373 CalOptima P&Ps (about 3,600 pages, 1.3M words, folders AA–PA). No APLs were included. Proposed: one engine with two entry points. |
| 09:49 | How would the pipeline work, stage by stage? | The P&Ps share one template (about 320 of 373 follow it closely). First trap found: the "Applicable to" boxes all appear in the text layer, ticked or not. |
| 09:55 | Confirmed the two jobs: Guide gaps, and questionnaire answers. | Plan: build the shared middle step first and test it on the questionnaire. |
| 10:35 | Asked about RAG, and how to handle figures and tables. | Figure 2 (p63) loses its checkmarks as text. The GG.1503 revenue-code table is jumbled, and Q53 needs it. The Guide has 235 links. Plan: read the Guide in full and search the P&Ps. |
| 10:46 | **"Do not use cheap options."** | A "best option" plan was written down: vision on every page, double extraction, a "what did we miss" pass, and whole-policy reads. |
| 11:05 | The Guide's checklist should be its own step. | Rules are extracted with sentence ids. The model cites ids and never retypes the text, and every must/shall sentence has to be accounted for. Examples: p100 (6 audiences × 3 topics), p110 (a deadline). |
| 11:20 | Prototype on Section VIII. | Parsed 145 pages, 90 footnotes, the Figure 5 table and 216 sentences (197 in scope). A must/shall sweep in code finds only 158 of 197. I wrote an answer key by hand: 83 obligations, 7 of them needing evidence outside the P&Ps. Found that footnote 73 still says "presumptive" (renamed "streamlined"). |

### Afternoon: the first billed run, and cost

| Time | What I asked or decided | Outcome |
|---|---|---|
| 14:25–14:49 | Set up the company API key in `.env`. | The key loads; its value is never printed. |
| 14:52 | Ran two independent extractions of Section VIII on Opus 5.5. | Run A: 96 rules, 0 key obligations missed, 188/197 sentences agree. Run B: 93 rules, 1 missed. $4.90 in total, more than expected (the Guide was about 111K tokens, not 76K). |
| 15:04 | **"I don't want to spend too much."** I stopped the adjudication step. | Decision: use Run A. Spend now needs an estimate and my approval. |
| 16:36 | Asked for the total API spend so far. | $4.90: the two extraction runs and one fix call. |

### Evening: change of approach, splitting the policies

| Time | What I asked or decided | Outcome |
|---|---|---|
| 18:53 | Paused. Reading every P&P in full against every rule (about 14M tokens per Guide run) is too expensive. Asked what an APL is. | 161 P&Ps cite APLs. GG.1503 (Sep 2024) predates APL 25-008. 117 P&Ps mention hospice. |
| 19:01 | Process only the Guide's "Updated January 2026" sections. | The ECM policies were last revised in Aug–Sep 2024 (GG.1330 in Jan 2025), so the updated parts are where new gaps are. The Guide has 22 updated sections on 21 pages. |
| 19:05 | **"No, stop, going too fast."** Asked to keep Medi-Cal policies only. | 251 of 373 P&Ps are Medi-Cal. The other 122 are OneCare/PACE only (107), administrative (11) or old Cal MediConnect (4). |
| 19:10 | Embed the policies for search. | Plan: split by the policy's own outline, local embeddings plus keyword search, and Reed reads only the top clauses. |
| 19:20 | Build the splitting step, in a fresh project folder (`readily-module-2`). | Clause pieces of at most 200 words, each with its policy title and parent headings. Purpose kept for finding policies, never as evidence. |
| 19:57 | What about the glossary? | Merge identical definitions across policies. Keep them out of the search and attach them when Reed reads a clause. |
| 20:01 | Which embedding dimensions? | Chose bge-large-en-v1.5 (1,024 dimensions, local and free). |
| 20:19–20:44 | First full split. | Six parser problems found and fixed: 249 → 251 policies, longest piece 737 → 221 words, unplaced lines 268 → 44, and 2,331 distinct definitions. |
| 20:50 | Asked about GraphRAG. | Not used: it would send the whole library through a model first. The splitter already extracts the links that matter (cites policy, cites APL, parent/child) for free. |
| 20:52 | Go: bge-large + keyword index. | Embedding took 59 minutes on CPU, once. |

### Night: testing the search

| Time | What I asked or decided | Outcome |
|---|---|---|
| 21:25 | How do we test the search? | Built a hand-labelled hospice set (15 questions) and an ECM set (12 rules + 4 known gaps). Found a real conflict while labelling: the APL requires the election form in 5 days, GG.1503 says 30. |
| 21:32 | Asked for an independent paraphrase set. | Wrote a prompt for a different model to write 20 reworded questions. I ran it and saved the reply. |
| 22:15 | First results. | Hospice 13–14 of 15 in the top 8. ECM only 8 of 12. |
| 22:23 | Change 1: ECM policies first. | No gain. The real cause was the word "MCP". |
| 22:29 | Rewrite "the MCP" to "CalOptima Health". | ECM improved to 9–10 of 12. On by default. |
| 22:34 | Change 2: keyword weight. | 0.5 is best on both sets: hospice 14, ECM 11. |
| 22:38 | Follow policy references. | No gain, and it added near-answers. Off. |
| 22:45 | Read neighbouring clauses. | Hospice 15/15. With ECM policies first, ECM 12/12. |
| 22:53 | Compare all five versions on the paraphrase set. | 20/20 for every version. Meaning-only scores 17/20, so the tuning holds on new wording. |
| 23:04 | Locked the search defaults. | Neighbours on, references off. Favouring GG.1503 made Q6 worse (6 → 12). |
| 23:11 | Label expected verdicts. | 33 items (17 hospice, 16 ECM). The second look was added. |
| 23:22 | Ran Sonnet 5.5 and Opus 5.5 on the 33 items ($2.17). | Sonnet: 24 exact, 28 acceptable. Opus: 21 and 26. Neither said "covered" wrongly. Sonnet chosen. |
| 23:36 | I wanted to see the answers and check them myself. | A standalone review page of every verdict test answer, with its quotes and clauses. |
| 23:46 | Approximate index (HNSW)? | Not needed: exact search over 7,755 vectors takes milliseconds. |
| 23:47 | Try a reranker. | bge-reranker-large: better ECM ranking, but 30–45 seconds per question and no more clauses read. |

---

## Friday, December 11: verdict quality, tables, the ECM run, the app

### Morning: rerankers, parts, the platform view

| Time | What I asked or decided | Outcome |
|---|---|---|
| 07:49 | Rerank 20 candidates instead of 40. | As accurate, at 19–27 seconds. |
| 07:59 | Try bge-reranker-v2-m3. | No better than large overall. Rerankers were later dropped (10:29). |
| 08:29 | Split questions into parts with Haiku 5.5. | 53 questions split for $0.0037. |
| 08:38 | Map the ECM Guide's January 2026 updates. | 20 updated parts, about 8,600 words. 47 of Run A's rules come from them. |
| 08:48 | **"This is supposed to be a platform for Alex."** | The design now assumes continuous use: versioned library, journal, re-checks when a policy changes. |
| 08:55 | Write the design document. | `docs/design.md`. |
| 09:08–09:12 | General clauses ("all Members") should count for hospice. Keep Sonnet. | Rule v1: 24 exact / 28 acceptable ($0.58). Three added sentences made it worse: 22 / 26 ($0.62). |
| 09:37 | Asked an independent agent to audit the labels. | 5 labels corrected (A36 conflict → partial, A35 covered → partial, A8, A12, A13). A number check on extracted rules caught 3 of 3 planted errors. |
| 09:50 | Findings. | A different set of items failed on each run, because Haiku split the same question differently each time. Fix: store parts once, with roles. |
| 09:59–10:07 | Get APL 25-008. | The DHCS site blocks automated downloads, so I downloaded it myself. 8 of 64 questions refer to lists that exist only in the APL. |
| 10:19 | Alex said some requirements are paraphrased but mean the same. Did we account for it? | Yes, in three places: meaning-based search, the independent paraphrase test set, and a verdict rule that different wording with the same meaning counts (defined terms, abbreviations, form names, billing codes). |
| 10:38 | First full 64-question run ($1.18). | 4 Yes. 12 of 17 labelled questions exact. |
| 10:43 | Idea: use the glossary when judging. | Noted; built later in the evening. |

### Midday: one policy dominating, tables, whole items

| Time | What I asked or decided | Outcome |
|---|---|---|
| 10:58 | Why is it all GG? | 76% of clauses read came from GG.1503. |
| 11:00 | Cap clauses per policy? | Any cap lowered hospice recall (15 → 13–14). Not used. |
| 11:18 | A score threshold? | Scores sit in a narrow band (0.028–0.033). Not usable. |
| 11:31–11:58 | Read tables as rows. | One row per clause: Q55 rank 42 → 2, Q14 14 → 8. 104 rows added across 7 policies. |
| 12:52 | Read whole items around a hit? | 94% of lettered items fit in 400 words. |
| 13:01 | 400 words, and handle "and" lists. | Whole items of up to 400 words, so a "…; and" list is never read half-way. |
| 13:26 | Add the Policy ↔ Procedure link after the windows test. | Small pieces + whole items read 1,217 words; with the link, 1,278. Windows read 2,276. Small pieces find more (45 vs 41 of 47). |
| 13:41 | Noted the timeline: the assignment arrived 40 hours earlier, and I started 28 hours earlier. | — |
| 14:28 | Compare windows vs small pieces on the full questionnaire. | Two billed runs ($2.73). Small + whole + link: 14 of 17 right, no failed quotes. Windows: 13 of 17, 2 failed quotes. |
| 14:49 | Is small + whole + link the best? | Yes. Locked in. The reranker would not fix the three remaining misses (Q20, Q25, Q55). |

### Afternoon: the ECM job

| Time | What I asked or decided | Outcome |
|---|---|---|
| 14:58–15:02 | Start the ECM job; updated parts only. Run the extraction. | 132 rules ($0.49): 70 mandatory, 51 recommended, 11 context. |
| 15:48–16:15 | Feedback on Q7, Q15, Q16, Q25, Q59, Q62 and HH.2022. | New rules: a purpose or legal source need not be in the policy, a duty stated as a negation counts, and definitions can be quoted. Re-run ($1.33): 14 of 17 exact, 15 acceptable. |
| 16:43–16:45 | ECM next; think about the user experience. | Gap list grouped by tier, conflicts first. |
| 16:57 | Kept the current verdict instructions as the safer option. | Strict on substance: when in doubt, not met. |
| 16:58 | Run the ECM check (70 mandatory rules, $1.41). | 44 gaps, 2 conflicts. 11 of 12 labelled ECM items right. "Transitional Rent" is in no Medi-Cal policy; all 9 streamlined-authorization rules are uncovered. |

### Evening: building the app

| Time | What I asked or decided | Outcome |
|---|---|---|
| 17:10 | The app specification. | Four tabs: Questionnaire, Guide updates, Policies, Profile (journal). |
| 17:15 | Email, sweep option, policy updates, hosting. | The app drafts the manager email; it never sends. A full-sweep option. Policy add/replace/retire. Hosting on Hugging Face. |
| 17:25 | — | The Guide parser fix recovered 33 lost list labels. Markers mode finds 22 parts. |
| 17:35 | Build the Guide tab. | Built. |
| 17:52 | Build the Questionnaire tab. | Passed 19, then 24, then 26 browser checks. |
| 18:13 | Build the Policies tab. | 40 browser checks passed. Test: GG.1503 edited from 30 to 15 days changes 1 of 46 clauses and marks the 60 answers that relied on it. |
| 18:59 | Run it locally. | Running at 127.0.0.1:8000. |
| 19:25 | **"The UI looks dreadful."** | Full restyle. |
| 19:30 | Give the AI a fictional name: Reed Readily, with a 3D figure. | Reed, with four moods (idle, thinking, happy, concern). |
| 20:01–20:18 | UI fixes. | A colour palette after Sanzo Wada's combinations, then a pale-blue theme. |
| 20:27 | Are we using any rule-based search for the questionnaire? | Partly: keyword search (BM25) and the "MCP" rewrite are rule-based; the rest is meaning-based. Quote checks and the final verdict are rules in code. |
| 20:32 | **"If a clause uses a term in the glossary, feed the definition to Reed all the time. This is crucial."** | Definitions: the policy's own first, else the AA.1000 glossary. Up to 60 per question, terms in the question first. |
| 22:44 | Write the README. | First full README. |
| 23:17 | Make the glossary searchable? | Tested two ways. Definitions in the search text: 43 vs 45 of 47 read. Off. |
| 23:44–23:56 | How does the guide update work? Check the recommended rules too, and use the glossary there as well. | The ECM check was widened to all 121 gap and recommended rules, with glossary definitions (run at 00:02). |

---

## Saturday, December 12: glossary runs, clean-up, tests, deployment

### Night (just after midnight)

| Time | What I asked or decided | Outcome |
|---|---|---|
| 00:01 | Definitions as their own search items? | Scores 0.65–0.85; no cut-off separates useful from noise. Off. |
| 00:02 | Run all 121 ECM rules with glossary definitions. | $4.22 (the estimate was $2.70). 42 gaps; 5 verdicts changed. |
| 00:29 | Run the questionnaire again with the glossary. | $2.10. 15 of 17 right; 7 verdicts changed. |
| 00:35–00:43 | Update the README; run locally. | Done. |

### Morning: clean-up, tests, the verdict modes

| Time | What I asked or decided | Outcome |
|---|---|---|
| 08:40–08:41 | Add TypeScript; check the job requirements. | TypeScript checks the plain JavaScript (`checkJs`). |
| 08:45–09:00 | Commit part by part; fix git errors. | The history was rebuilt as 8 clean commits. No mention of the coding assistant in the code; the model is "Reed". |
| 09:05 | Where does the glossary come from? | AA.1000 (781 definitions) plus each policy's own glossary. |
| 09:07 | Tests and CI. | Unit tests, ruff and tsc. 70 passing at first, with 2 known bugs. |
| 09:26 | Fix the bugs. | The number-word bug: "seventy-two (72)" became "70-72". 272 of 7,755 pieces fixed; search ranks unchanged. |
| 09:53 | Re-run the 7 affected questions ($0.22). | Q54 flipped to covered (wrong). |
| 10:01–10:30 | Try a lenient verdict mode: several quotes per part. | Built, with a code check that combined quotes come from related policies. |
| 10:44–10:54 | Evaluate lenient vs strict. | Strict: 30 of 33 ($1.03). Lenient: 29 of 33 ($1.30). Neither said "covered" wrongly. |
| 11:12 | Keep lenient as an experiment. | Strict stays in the app. The README documents both. |

### Afternoon: Q54, CI, deployment

| Time | What I asked or decided | Outcome |
|---|---|---|
| 14:04–14:09 | Fix Q54 and re-run ($0.08). | "Stricter" is now judged by its effect. Q54 is a conflict (right). H54 added to the test. |
| 14:15 | CI. | The first CI run passed. |
| 14:22–14:43 | Deploy. | Full CI: tests, Docker image build, smoke test. A line-ending bug in the index hash was fixed. 106 tests. |
| 14:50 | Hugging Face Docker Spaces need PRO ($9). | Chose it over Cloud Run and Render. |
| 14:57 | Keep-awake and a private dataset for saved work. | Saved work syncs every 2 minutes. Keep-awake is off until `KEEP_AWAKE` is set. |
| 15:12–15:41 | Pushed, set the secrets, deployed. | Live at the Hugging Face Space. |
| 15:42–15:47 | Upload checks and fixes. | Refuse unreadable files, missing or merged questions, and a wrong APL. 112 tests. |
| 15:59 | CI passed on the deploy. | — |
| 16:13 | Remove the manager's email address; add a back button. | Done; "Back to questionnaire" keeps the position. |
| 16:23–16:27 | Where is the data kept? | In a private Hugging Face dataset. Explained the restore order. |
| 16:28 | Missing questions in an upload. | Now refused with the question numbers. |
| 16:34–16:54 | Tables and figures in the Policies tab; do both. | Tables shown as grids. A stale-cache bug fixed. |
| 17:19 | Reed said the new questionnaire was answered, but no answers were shown. | A deploy restarted the live site mid-run, and the page took the lost job as finished. Fixes: the page now reports a restart and resumes without paying twice for answered questions; deploys wait until no Reed job is running; the site saves at once when it shuts down. |
| 17:48 | Keep Test_dummy. | Kept as a consistency check. |
| 18:09–18:11 | Compare Test_dummy with the original. | 51 of 64 match, 4 Yes/No flips. Causes: no APL attached, newer part splits, run variance. |
| 18:18 | Add a warning. | A warning when a questionnaire is uploaded without its APL. 129 tests. |
| 18:51 | Pushed both. | A picture/diagram warning for P&P pages. 132 tests. |
| 19:17 | Write the documentation. | This journal, [ARCHITECTURE.md](ARCHITECTURE.md), [FUTURE_WORK.md](FUTURE_WORK.md) and [EXPERIMENTS.md](EXPERIMENTS.md). |

### Evening: an export for Alex

| Time | What I asked or decided | Outcome |
|---|---|---|
| 20:07–20:11 | The Review rules step needs an export, so Alex can check the rules herself if she does not trust Reed's gap check. | A Word export of every rule: the Guide's own wording, its page, and its part of the Guide; Reed's checks are left out. 32 pages for the 132 ECM rules. 136 tests. |
| 20:19 | If we did not use HNSW, what did we use? | Exact search: the question is compared with every clause. |

---

## Sunday, December 13: testing search on an outside benchmark, and moving to Postgres

### Morning: a database for search, and an outside test set

| Time | What I asked or decided | Outcome |
|---|---|---|
| 10:18–10:28 | What about IVF? | Not used, for the same reason as HNSW: exact search over 7,755 clauses takes milliseconds, and an approximate index can miss a clause. |
| 10:35–10:56 | Redesign the back end around PostgreSQL with pgvector, with search run as queries. Wrote down the flow: prepare the policies once, embed the question, search inside PostgreSQL. | Plan: meaning search (pgvector), keyword search and policy matching all inside the database. |
| 10:59–11:03 | Definitions should be part of search, as a third layer. | Built two options, both off by default: glossary expansion of the question, and a definition layer as an extra signal. |
| 11:08 | Find an outside dataset to test the search. LegalBench-RAG, because it needs no model calls and so is free. | Lawyers marked the exact text that answers each question. Contracts cut into 500-character pieces, as in the paper. |
| 11:39 | The definitions test on our own sets finished. | Worse on our own sets (ECM MRR 0.49 → 0.33 with the layer). Off. |
| 11:40 | **"We need to try all methods on the LegalBench-RAG dataset."** Other datasets were not reliable enough. | Every search setting was run on LegalBench-RAG. |
| 11:48–12:08 | Split the LegalBench questions into parts with Reed, and grow the sample to 585 questions with some longer ones. | 585 questions over 51 contracts. The split cost $0.05 in total. Embedding finished at 12:53. |
| 13:14 | Also compare how the search runs: exact search in Python, pgvector exact, pgvector HNSW, pgvector IVFFlat, and Postgres's own text search against BM25. | Finished at 14:27. pgvector exact matched Python exactly (recall@8 29.5). HNSW had the same recall, with 98.6–99.8% of the top 200 the same. IVFFlat lost clauses (26.0–29.7). BM25 computed in SQL gave the same top 200 on 585 of 585 questions. `ts_rank` scored lower (27.9) and was 6× slower. |

### Afternoon: the target design, and the main database

| Time | What I asked or decided | Outcome |
|---|---|---|
| 13:53–14:00 | The final architecture: a separate vector database with pgvector; BM25 computed in SQL from stored word counts; the rankings merged by RRF in SQL. | Written into [ARCHITECTURE.md](ARCHITECTURE.md). |
| 14:13–14:19 | Build the full system. **"Supabase, same project for both, start phase 1 locally."** | The main database and the vector database as two schemas in one Supabase project, built and tested on a local Postgres first. |
| 14:36 | **"We need to think of this as a whole system, not just a demo."** | A standing rule for the design. |
| 14:41–14:56 | Brute force or HNSW? If search is good, why a reranker? | Exact search wins on quality and upkeep, HNSW only on speed in a much larger library. A reranker helps only if it brings in clauses ranked too low to be read; measured in the evening. |
| 15:01–15:04 | Reviewed the LegalBench-RAG results for every method. | Recall@8: meaning 24.8, keywords 12.4, both 21.4, Readily's ranking 22.5, with neighbouring clauses 29.5. Definitions used for search: within ±1 point. Searching by question parts: no gain. |
| 15:06 | Test the keyword weight on Readily's own labelled questions. | 0.5 stays: Reed reads the right clause for 45 of 47 (42 with keywords off). Keywords lowered recall on the contracts, but our own policies need them: without them ECM rule A36 drops from rank 5 to 27. |
| 15:46 | What does the $19 mean? | The API spend in the ledger since Thursday afternoon, about $19.50, all on approved runs. |
| 15:51–16:08 | How are documents added when Alex uploads them? Separate tables per document type; keep versions; the glossary in its own table, pointing to the policy and page; one row per policy version. | `policies` (one row per version: current, superseded or retired), `policy_clauses`, and `policy_glossary`. Import: 251 policies with their PDF hashes, 7,755 clauses, 4,571 glossary rows. Every vector identical to the files. |
| 16:19–16:21 | Can the database give back the exact PDF from its hash? | No; the hash proves which file was used. Linking to the Drive copy is left for later. |
| 16:37 | Fix the "Term" header bug in the splitter. | Glossary tables headed Term / Definitions are now read, and definition ids are unique. All policies re-split and compared with the stored output. |
| 16:51–17:36 | Set up Supabase. I created the project and ran the migrations from my own command window. | The policy and glossary tables applied and filled. |
| 17:39–17:50 | Build the questionnaire, Guide and APL tables, confirming each design first. Answers must keep the policies used, Alex's notes and Reed's answer; Guide rules must keep their status. | Tables for questionnaires and their questions, Guides and their rules, and APL passages. |
| 18:18–18:24 | Imported the rest into Supabase. | APL 25-008: 133 passages. 64 questions, each linked to its APL passages, with answers. 132 Guide rules, 121 checked by Reed. 1,532 spend entries. |
| 18:26–19:21 | Recheck, then build the vector database. | Tests passed. 2,595 new texts embedded in 19 minutes. On all 64 questions, the SQL search gave the same top 1, 8 and 20 clauses as the Python search. Definitions differed on 21 of 64, because a wording shared by several policies was counted once per policy. Both fixes made, and the vector database rebuilt. |

### Evening: model size, the reranker, the embedding service

| Time | What I asked or decided | Outcome |
|---|---|---|
| 19:37–20:01 | Built the vector database on Supabase. | The vector extension had to be installed first (`db.py migrate search`). |
| 19:40–20:23 | Have we tested other embedding sizes? Test small and base on LegalBench-RAG, with speed and size. | Recall@8 with neighbours: small 26.3, base 28.1, large 29.5. Per question: 25, 83 and 280 ms. Memory: 0.6, 0.9 and 1.7 GB. Kept bge-large ([EXPERIMENTS.md](EXPERIMENTS.md) 3.18). |
| 19:51–19:59 | Run the reranker with neighbours on LegalBench-RAG. | Reranking the top 40: recall@8 32.1 against 29.5, but about 30 seconds per question, and no change in what Reed reads on our own sets. Left off ([EXPERIMENTS.md](EXPERIMENTS.md) 3.17). |
| 20:06–20:17 | Walk through a questionnaire upload to Reed's answers. | The whole question is searched; its parts go to Reed so he judges each one. **"I think we did enough tests and I don't want to spend more."** |
| 20:02–22:04 | Plan and build an embedding service in its own private Space. | It worked: the same vectors as the local model and the same search results. Set aside for **one Space**: with one app server, a second Space adds a key and a network call and improves nothing. |
| 22:12 | Commit. | Seven commits: the splitter fix, the databases and the import, embedding, uploads, the vector database, the docs, and the spend. |

### Night: the app on Postgres

| Time | What I asked or decided | Outcome |
|---|---|---|
| 22:16–22:26 | Step 5: Reed on Postgres, with the design as written. | — |
| 23:01–23:09 | Why is the search different from yesterday's? | The database query ranked only the top 200, so ECM rules and "look again in policy X" differed. I first chose to keep the in-memory search, reading from the database. |
| 23:41–23:47 | **"We need the vector database. It is what we have been building the whole day."** | Switched: the app now searches the vector database, ranking deeply enough for ECM rules and "look again". |

---

## Monday, December 14: exact search, the live database, the docs

### Night (just after midnight)

| Time | What I asked or decided | Outcome |
|---|---|---|
| 00:07 | Remove the HNSW index and run the comparison again. | HNSW had missed a top-200 clause in 120 of the app's 223 searches and changed what Reed reads in 8. Exact search takes about 150 ms against 130 ms. The index was dropped (search migration 0002), and all 223 searches now match the old search. |
| 00:08 | Add the reranker? | Not yet: no change on our own sets, and 20–30 seconds per question. |
| 00:10 | **"Let's just finish steps 5–8."** | — |
| 00:23–00:31 | Step 6: answers in table columns, with everything we had before: the explanation, the policies Reed saw, the parts met and not met. | Columns added to the existing questionnaire and Guide tables. Both tabs now read and save there, and the database journals Alex's edits. |
| 01:07 | Step 7. | A background worker keeps the vector database in step with the main one, retrying every 60 seconds and backing off to 30 minutes. The Policies tab shows how many changes are waiting. |
| 01:15–01:29 | Step 8: move the live site's saved work into Supabase. | One transaction: 21 records, Test_dummy, Alex's 4 live decisions and 137 live spend entries ($2.10). The check passed. The 1,532 older spend entries were moved to Chicago time. |
| 01:30–01:44 | Update the docs, commit, deploy; add `DATABASE_URL` to the Space. | CI passed. The live site runs on Postgres, with no changes waiting for the vector database. |
| 01:49–01:58 | Clean the repo; show times in Chicago time. | CI passed (tests, build, smoke test, deploy), and the live site shows Central time. |
| 02:06–02:13 | Shorten the README to the system, each job, and the tests behind each setting. | 535 → 323 lines. |
| 02:12 | Update this journal. | — |

---

## Summary

| | |
|---|---|
| Elapsed | Thu 09:27 → Mon 02:13, about 89 hours including three nights |
| API spend | About $24.45 in total, all on approved runs; Sunday's only billed run was the LegalBench question split ($0.05). Runs on the live site, such as Test_dummy, cost another $2.10. Every search test on LegalBench-RAG was free. |
| Final accuracy | Verdict test 30/33, with no false "covered". Questionnaire 15 of 17 labelled questions right. Search: the right clause is read for 45 of 47 labelled questions, and on LegalBench-RAG (585 questions) the app's search reaches recall@8 of 29.5%. |
| Delivered | A deployed app with four tabs, running on Postgres (a main database and a vector database on Supabase), CI/CD, 236 unit tests, and the documentation |
