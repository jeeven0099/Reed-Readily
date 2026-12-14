# Future work

The present system is a working single-analyst version: one library, one user, one live site. This document lists what comes next, grouped by theme and ordered within each group by value to Alex. Each item says why it matters and what evidence points to it. The evidence is in [EXPERIMENTS.md](EXPERIMENTS.md).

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

## 6. Engineering

| Item | Why |
|---|---|
| **Stricter TypeScript checking** | The front end is checked with `strict: false`. Turn on strict mode, starting with null checks, and fix what it finds. |
| **End-to-end browser tests in CI** | The browser checks of the three tabs were run by hand. Add them to CI. |
| **Tests for the guide parser** | The parser fix that recovered 33 lost list labels has no test of its own yet. |
| **Clean-up** | Remove the old local history branch and the scratch files from the experiments. |
