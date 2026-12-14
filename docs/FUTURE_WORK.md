# Future work

The present system is a working single-analyst version: one library, one user, one live site. This document lists what comes next, grouped by theme and ordered within each group by value to Alex. Each item says why it matters and what evidence points to it. The evidence is in [EXPERIMENTS.md](EXPERIMENTS.md). It starts with what was deliberately left out, so those are not mistaken for gaps.

---

## Deliberately not built

These were chosen against, not forgotten. Each says why, and the measured ones point to their evidence. Things not built *yet* are in sections 1–7 below.

### Features Alex does not have, by choice

| Not built | Why |
|---|---|
| **Undo for policy changes** (restore an old version, bring back a retired policy) | Every add, replace or retire is previewed before Alex applies it. Old versions stay in the main database as the record of what Reed read. To go back, Alex uploads the old PDF again: it goes through the same preview, indexing and flagging of affected answers as any other change, so nothing is restored without being checked. Undo in the Guide-updates tab removes only Alex's decision on a rule; it never changes a policy. |
| **Sending email** | Reed drafts the manager email; Alex sends it. A compliance finding goes out under her name, after she has read it. |
| **Re-checking answers automatically when a policy changes** | Affected answers are flagged at once (60 in the GG.1503 test). A re-check is billed, so it waits for Alex, with an estimate first. |
| **Running the full guide sweep** | Offered in the app (about $2) but not run. The ECM policies were last revised in Aug–Sep 2024, so the "Updated January 2026" parts are where new gaps are. |
| **All 373 policies** | Only Medi-Cal policies are loaded. A OneCare- or PACE-only clause cannot meet a Medi-Cal rule. |
| **Reed reading every P&P in full for every rule** | About 14 million tokens per guide run. Search puts the right clause in front of Reed for 45 of 47 labelled questions. |

### Tried, measured, and left off

| Not built | Evidence | Where |
|---|---|---|
| **Reranker** | 17–27 seconds slower per question and no change in what Reed reads on our sets. On LegalBench-RAG it added 2–3 points of recall. | EXPERIMENTS 3.9, 3.17 |
| **Approximate vector index (HNSW or IVFFlat)** | HNSW changed what Reed reads in 8 of 223 searches; IVFFlat lost clauses. Exact search takes about 150 ms. | EXPERIMENTS 3.10; ARCHITECTURE 12 |
| **Following every policy reference** | No clause gained, and it added near-answers. Replaced by the second look, which follows a reference only when Reed asks. | EXPERIMENTS 3.6, 3.15 |
| **Definitions in search** | Added to the search text, right clauses read fell from 45 to 43 of 47 (hospice 15 → 13). As their own search items they added nothing the clauses did not already bring. Definitions are given to Reed for reading instead. | EXPERIMENTS 3.13, 3.14 |
| **A cap on clauses per policy, or a score cut-off** | Every cap lowered hospice recall (15 → 13–14). Top scores sit in a narrow band (0.028–0.033), so no cut-off separates good from bad. | EXPERIMENTS 3.11 |
| **Lenient verdict mode** | Strict: 30 of 33 for $1.03. Lenient: 29 of 33 for $1.30. Kept as an experiment only. | EXPERIMENTS 4.5 |
| **Opus 5.5 for verdicts** | As accurate or less on the 33-item test, at a higher price. | EXPERIMENTS 4.1 |
| **GraphRAG** | It would send the whole library through a model before the first question. The splitter already extracts the links that matter, free, and each traces to the PDF. | ARCHITECTURE 12 |
| **A paid embedding API** | A second key and a cost on every search. The local model is free. | EXPERIMENTS 3.1 |
| **A separate embedding service** | Built and tested: same vectors, same search results. Set aside because, with one app server, it adds a second Space, a shared key and a network call for no gain. | ARCHITECTURE 13 |

---

## 1. Accuracy

| Item | Why | Evidence |
|---|---|---|
| **Flag answers that change between runs** | The same question on the same clauses can get a different verdict on a second run. An answer that changes is one Alex should look at first. Run each question twice, or re-run only borderline ones (partial, conflict, a single quote), and mark disagreements as "check this". | Test_dummy matched the original on 51 of 64 questions, with Q40 changing from run variance alone. Q54 gave conflict, then covered, on the same clauses. |
| **Re-answer the questions whose split changed** | Q32 and Q34 got a probably-correct "Yes" with newer part splits. The stored splits for these may be the problem, not the verdict. | Test_dummy comparison |
| **Re-check Q4 and Q36** | Both moved from covered to partial when glossary definitions were added. Q36 is probably wrong. | Run 5 |
| **Fix the H55 split** | The stored part asks the policy to *state* a fee-for-service rule that GG.1503 follows without stating. Reed's verdict follows the split, so the split needs fixing. | Verdict test |
| **Review the A17 label** | Reed's "partial" looks right: GG.1354 III.B.2 does not list "First 5" data. The label probably needs changing. | Verdict test |
| **H20 and the "may" questions** | Permissions ("the MCP *may* require documentation") are still judged unevenly. More labelled examples of permissions would settle the rule. | H20 is missed in both strict and lenient modes |
| **Hand-check the three unchecked ECM changes** | IV.0.3 and IV.1.C.cs.3 (now conflicts) and IV.7.B.1 (now not covered) changed when the glossary was added, and nobody has read them yet. | ECM run with glossary |
| **Streamlined authorization** | All 9 rules came back not covered. That is either a real gap (the policies never name it) or a vocabulary miss. A small hand-checked map of old and new names ("presumptive" ↔ "streamlined") would tell the two apart. | ECM first run |
| **A larger, independent test set** | Every set has 12–34 items, and most were labelled during the build, so a one-item change is noise. A second analyst should label 50–100 more questions and rules, kept apart from tuning. | All test sets |
| **Learn from Alex's approvals** | Each time Alex accepts or changes an answer, or adds or removes a citation, she gives a labelled example, and the journal already keeps it next to Reed's original answer. Reed would use these in four ways. (1) Reviewed answers grow the test set without a separate labelling effort. (2) A citation Alex adds is a clause search missed, so search can be measured and its settings re-tuned on real misses. (3) When Reed answers a new question, he is shown Alex's past decisions on similar ones, with her reasons. (4) Changes she keeps making ("partial" made "covered" for general clauses, say) point to a rule in Reed's instructions to fix. The model itself is never retrained. Each change is kept only if it scores better on a test set it was not tuned on, so one unusual decision cannot shift every answer. | Every review is journaled with Reed's original answer |
| **Try Opus 5.5 on the full questionnaire** | Opus was no better on the 33-item test, but a full 64-question run (about $2.40) would confirm it on harder questions. | Sonnet vs Opus |

---

## 2. Search

| Item | Why | Evidence |
|---|---|---|
| **Plan-wide topics** | Some answers live in a general policy that never names the topic. For example, Q7's answer is in HH.1105, at rank 65. A slot for the best clause from the plan's general policies (member rights, grievances, UM) would reach these. | Q7 |
| **Q62 search miss** | The answer, GG.1503 III.A, ranks 11th, just outside what Reed reads. | Run 4 |
| **Longer-input embedding model** | bge-large reads at most 512 tokens, which forces small pieces. A long-context model such as bge-m3 could embed whole items directly. Test it on the same three sets before switching. | Whole items gave the largest verdict gain |
| **Store the hand-checked name map** | The same old/new name map as above, used in the keyword search, so a Guide term finds a policy's older term. | Streamlined authorization |

---

## 3. Reading the documents

| Item | Why |
|---|---|
| **Tables split across pages** | A table that continues on the next page is read as two tables. Joining them keeps rows with their headings. |
| **Figures and scanned pages** | The ECM Guide's Figure 2 (page 63) loses its checkmarks as text. A P&P page that is a picture yields no text. A vision pass on flagged pages only, not every page, would read them. The app already warns when a page looks like a picture. |
| **Reuse a stored APL automatically** | When a questionnaire cites an APL already in the library, attach it without asking Alex to upload it again. Test_dummy showed what happens without it: 4 Yes/No answers flipped. |
| **Policy attachments** | Some deadlines live in attachments that were not provided. For example, GG.1508's routine deadline is in an attachment. Ingest attachments as their own documents. |
| **Definitions extraction review** | The glossary merge keeps 1,380 alternative wordings apart. Check a sample for real differences in meaning, since those can be compliance findings in themselves. |

---

## 4. The Guide-updates job

| Item | Why |
|---|---|
| **Extract the rest of the guide** | So far only the "Updated January 2026" parts have been extracted. A full sweep covers 58 parts (about 41,800 words). Extracting the roughly 36 parts not yet done costs about $2 (at about $0.05 a part), and checking costs about $0.035 per rule found. It is offered in the app, but has not been run. |
| **Change detection without markers** | The next guide may not mark its updates. Compare the new guide with the stored previous version sentence by sentence and extract only what changed. |
| **Invalidate evidence when a policy changes** | Already partly done: a replaced policy marks the answers that relied on it (60 answers in the GG.1503 test). Next: re-check those automatically, with an estimate first. |
| **Let Alex widen a rule's search** | Guide rules favour the program's own policies (3 of every 4 slots). Some rules are met by general policies (authorization, grievances). An option to check a rule with no preference would catch those. |

---

## 5. Platform for continuous use

Storage is now in Postgres: a main database and a vector database (ARCHITECTURE.md section 13). `docs/design.md` describes the rest of the target platform.

| Item | Why |
|---|---|
| **Database follow-ups** | Done: policies, questionnaires, guides, answers, reviews, the journal and spend are in the main database, and search ranks in the vector database. Still to do: run `search_db.py check` on a schedule (today it runs by hand), and move uploaded PDFs from the private dataset to object storage. |
| **Job queue** | Billed runs now run as background threads in the web server. A proper queue would survive restarts, allow retries, and show a run's history. |
| **Accounts and roles** | Replace the single passcode with sign-in, an analyst and a reviewer role, and per-user journals. |
| **Assigning and approving** | Let Alex assign a gap to a policy owner and track it until the policy is revised. |
| **Timing and monitoring** | Record search and model time per question, cost per run, and error rates, and alert on failures beyond the present uptime check. |
| **Spend limits** | A monthly budget, with the app refusing billed runs past it. |

---

## 6. HIPAA compliance

Today Readily works on policies, guides, APLs and questionnaires. None of these hold members' health information (PHI), so HIPAA's rules for PHI do not apply to what it stores now. That changes as soon as PHI gets in, for example through a policy attachment with a sample member letter, a note Alex types about a member's case, or a future job that checks real cases against the policies. Before Readily runs at CalOptima, it needs to be ready for that. CalOptima's own privacy P&Ps are already in the library and would set many of the rules: HH.3015 covers member authorizations for using and disclosing PHI, and HH.3020 covers reporting security incidents and breaches.

### Already in place

| Safeguard | How Readily meets it today |
|---|---|
| **Audit trail** | The journal and the spend record cannot be edited or deleted. A database trigger journals every change to Reed's answer or Alex's review, so no code path can skip it. |
| **Integrity** | Every quote is checked against the clause text in code. Old policy versions are kept, so each answer names the exact text Reed read. |
| **Encryption in transit** | The site is served over HTTPS. A remote database is reached over TLS only. |
| **Least data to the model** | Reed is sent only the question and about 12 clauses (0.3% of the library). Embeddings are made on the app server, so no text goes to an embedding service. |
| **Secrets** | The API key and database addresses are kept out of the repository and the image, and no command prints them. |

### Still to do

| Item | Why |
|---|---|
| **Business associate agreements** | Every outside service that would store or see PHI needs a signed BAA with CalOptima: the model provider (Anthropic), the database host (Supabase), and the app host and file storage (Hugging Face today). A service that will not sign one is replaced, or that part moves into CalOptima's own cloud. For the model provider, zero data retention as well. |
| **Sign-in for each person, and automatic log-off** | HIPAA requires each user to be identified. A shared passcode does not do that, and today anyone with the link can read the site. This extends "Accounts and roles" (section 5): single sign-on through CalOptima's identity provider, multi-factor sign-in, and sessions that time out. |
| **Record who viewed what** | The journal records changes, not reads. Audit controls for PHI cover who opened it too. |
| **Keep PHI out of places it cannot be erased from** | Saved model responses (`data/llm/responses`) and policy text are committed to the Git repository. That is fine for policies, but PHI in Git history cannot be cleanly removed. Keep the response cache in the main database only, and stop committing saved data. |
| **Check uploads for PHI** | Before a PDF enters the library, flag member names, ids and dates of birth, and let Alex redact or remove them. This works like the existing warning for pages that are pictures. |
| **Encryption at rest** | Confirm and document encryption for the database, the file storage and the backups, and limit who can reach the database directly. |
| **Retention, backup and disposal** | A written schedule for how long answers, journals and uploads are kept, how backups are restored and tested, and how data is destroyed at the end. The journal, which cannot be deleted, has to fit that schedule. |
| **Risk analysis and breach response** | A documented risk analysis before go-live, reviewed after each significant change, and a tested path from an incident in the app to CalOptima's breach process (HH.3020). |

---

## 7. Engineering

| Item | Why |
|---|---|
| **Stricter TypeScript checking** | The front end is checked with `strict: false`. Turn on strict mode, starting with null checks, and fix what it finds. |
| **End-to-end browser tests in CI** | The browser checks of the three tabs were run by hand. Add them to CI. |
| **Tests for the guide parser** | The parser fix that recovered 33 lost list labels has no test of its own yet. |
| **Clean-up** | Remove the old local history branch and the scratch files from the experiments. |
