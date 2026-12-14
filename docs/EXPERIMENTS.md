# Experiments and results

This document lists every variation tried while building Reed Readily, on every test set, with its numbers and the decision taken. Experiments are grouped by pipeline stage and listed in the order they were run within each stage. Times are CST, December 10–13, 2026.

The test sets are small, a few dozen items each, and most were labelled during the build. A difference of one item is often noise. Where that matters, the text says so.

---

## 0. The test sets

| Test set | Size | How it was made | Measures |
|---|---|---|---|
| **Section VIII answer key** | 197 in-scope sentences → 83 obligations (including 53 *must*, 13 *should*, 5 *must not*) | Labelled by hand from ECM Guide Section VIII before any model ran. 7 of the obligations need evidence outside the P&Ps. | Rule extraction: missed obligations, merged or invented ones, dropped numbers |
| **Hospice retrieval** (`data/eval/hospice_retrieval.json`) | 15 questionnaire questions + 2 expected gaps (Q2, Q9) | The answering clause was found by reading the policies with text search, **without** using the search engine, so the key is not biased toward it. Where several clauses answer, any counts. | Search: is the right clause in the top 1 / 3 / 8, is it among what Reed reads, and mean reciprocal rank (MRR) |
| **ECM retrieval** (`ecm_retrieval.json`) | 12 rules from the "Updated January 2026" parts of Section VIII + 4 expected gaps | Labelled the same way, from the ECM policies. | Search across several policies |
| **Paraphrase** (`paraphrase_retrieval.json`) | 20 questions, one per sampled clause across the policy folders (AA, DD, GG …), excluding hospice and ECM | Written by a **different model** from a fixed prompt (`paraphrase_prompt.md`), told not to reuse any run of 4 words from the clause. Independent of the search tuning. | Search on wording that differs from the policy |
| **Verdict labels** (`verdict_labels.json`) | 33 items (17 hospice "H", 16 ECM "A"), then 34 with H54 | Expected verdict per item, plus "acceptable" alternatives a careful reviewer could defend. An independent agent check revised 5 labels (A8, A12, A13, A35, A36). Now 12 covered / 13 partial / 1 conflict / 7 not covered. | Verdicts: exact, acceptable, Yes/No agreement, false "covered" |
| **Questionnaire key** | The 17 hospice items above, inside full 64-question runs | Same labels | End-to-end accuracy of a full run |
| **Planted number errors** | 3 rules with a changed number or unit | Written by hand | The number check on extracted rules |
| **Upload fixtures** (`tests/test_questionnaire_upload.py`) | Small PDFs generated in the test | Good file, non-questionnaire, no text, damaged, missing or merged question, wrong APL | Upload checks |
| **Test_dummy** | The same 64-question hospice PDF uploaded again on the live site | A real upload through the app | Run-to-run consistency |
| **LegalBench-RAG** (`readily/legalbench_rag.py`) | 585 questions over 51 contracts: all of privacy_qa and contractnli, the contracts of a third of maud and two thirds of cuad, from the benchmark's 194-question "mini" sets | Outside benchmark (Pipitone & Alami, 2024): the exact characters that answer each question are marked. Contracts are cut into 500-character pieces, as in the paper. | Search only: recall@k, the share of the answer's characters in the top k pieces, the four datasets weighted equally |

**Metrics used below:**
- **Top k:** the right clause is among the first k results.
- **Read:** the right clause is anywhere in what Reed reads (top 8 plus additions).
- **MRR:** mean of 1 / rank of the first right clause. Rank 1 = 1.0, rank 2 = 0.5, and so on.
- **Exact / acceptable:** the verdict equals the label, or is one of the label's acceptable alternatives.
- **False covered:** Reed said "covered" where the label says otherwise. This is the costliest error.

---

## 1. Rule extraction from the guide

### 1.1 Code sweep for obligation sentences (Thu 12:27, free)

A sweep in code for *must / shall / required* sentences in Section VIII flagged **158 of 197** in-scope sentences. The other 39 carry obligations without those words ("MCPs are expected to …", "… is a requirement"). **Decision:** a keyword sweep is not enough. Extraction needs a model, with every sentence accounted for.

### 1.2 Opus 5.5 extraction, two independent runs (Thu 14:52, $4.90 in total)

Reed read Section VIII with sentence ids and returned rules that cite ids. It never retyped text. Every sentence had to be used or ruled out with a reason.

| | Run A | Run B |
|---|---|---|
| Rules | 96 | 93 |
| Sentences ruled out | 35 | 40 |
| Sentences where the run agrees with the key (of 197) | **188** | 185 |
| Key obligations missed (of 83) | **0** | 1 (VIII-007) |
| Numbers dropped | 0 | 0 |
| Cost | $1.96 | $2.07 |

- A fix call cost $0.87.
- The guide was about 111K tokens, not the 76K estimated.
- The adjudication step was stopped on cost.
- 8 of the disagreements were the key's fault: 4 "why" sentences, 2 list introductions and 2 examples.
- 65 key obligations matched exactly one Run A rule; 18 matched two, because Run A split them more finely.

**Decision:** use Run A. Do not pay for two runs and an adjudication in production; rely on the sentence-accounting check instead.

### 1.3 Number check (Fri 09:48, free)

`rule_checks.py` requires every number, unit and month in a rule to appear in its source sentences.

| | Result |
|---|---|
| Planted errors caught | **3 of 3** |
| Real rules flagged (of 96) | 1 |

**Decision:** keep it. A flagged rule goes to Alex, not into the check.

### 1.4 ECM "Updated January 2026" extraction (Fri 15:07, $0.49)

Sonnet 5.5 extracted the 20 updated parts (about 8,600 words):

| | Count |
|---|---|
| Rules | 132 |
| Mandatory (gap tier) | 70 |
| Recommended | 51 |
| Context | 11 |
| By section | VIII 46 · VII 24 · IV 46 · VI 16 |
| Number-check flags | 5 |

### 1.5 Guide parser fix (Fri 17:25, free)

| | Before | After |
|---|---|---|
| List labels lost | 33 (5 of them marked "Updated") | 0 |
| Sentence ids changed | — | 0 of 1,742 |
| "Updated markers" mode | — | **22 parts, about 9,400 words** (the hand-checked map used for the first extraction had 20) |
| Full sweep | — | 58 parts, about 41,800 words |
| Hand-mapped sentences found (of 360) | — | **355**, plus 42 more the hand map had missed |

---

## 2. Splitting the policies

### 2.1 First full split vs fixed split (Thu 20:19–20:44, free)

| | First run | After six parser fixes |
|---|---|---|
| Medi-Cal policies included | 249 (GG.1112 and FF.3001 missed: their header is a ruled box) | **251** |
| Clause pieces | 8,091 (some were glossary text) | **7,679** |
| Longest piece | 737 words (AA.1000 split as clauses) | **221 words** |
| Lines the parser could not place | 268 | **44** |
| Glossary | mixed in with the clauses | 4,571 entries → **2,331 distinct definitions** in their own file |

The fixes covered:
- duplicate clause numbers in the source (GG.1505 has two "13.");
- table footnotes breaking a list (GG.1600);
- headings slightly to the right (GG.1118);
- AA.1000 read as 781 definitions instead of clauses;
- Roman numerals above xx.

Splitting all 251 policies takes about 25 minutes on a laptop CPU. Embedding takes 59 minutes once. The longest search text is 409 tokens, under the model's 512 limit.

### 2.2 Glossary merge (Thu 19:59, free)

On GG.1353 + GG.1354, 52 glossary entries became 39 distinct definitions. Thirteen terms were worded identically in both. Different wordings of the same term are kept apart: 1,380 of them across the library.

### 2.3 Table rows as clauses (Fri 11:29–12:46, free)

Before this change, a table was one piece, or was jumbled across pieces. **Change:** one row per clause, with the column headings repeated in each, and rows under 12 words joined to the next row. Seven policies changed: 7 pieces were removed and 104 rows added.

Rank of the right clause for the questions whose answers are in tables:

| Question | Before rows | Rows only | Rows + parent's first sentence as lead-in |
|---|---|---|---|
| Q14 (certification table) | 14 | 8 | **6** |
| Q20 | 4 | **7** | 11, not read |
| Q55 | 42 | **2** | 12, not read |
| Q40 | 6 | **4** | 5 |
| Q3 | 4 | — | — |
| ECM set, read (of 12) | — | **11** | 10 |

**Decision:** rows only. Adding the lead-in to rows pushed Q20 and Q55 out of what Reed reads.

### 2.4 Parent lead-in in the search text: first 30 words vs first sentence (Fri 14:23, free)

| | Hospice read (15) | ECM read (12) | Paraphrase read (20) |
|---|---|---|---|
| First 30 words (cut mid-sentence) | 15 | **11** | not tested |
| First sentence, up to 60 words | 15 | 10 | 20 |

The only difference is ECM A12, at rank 7 vs 9. **Decision:** kept the first sentence, which reads cleanly. The difference is one borderline item.

### 2.5 How many lettered items fit whole (Fri 12:59, free)

This sets the limit for reading a whole item (section 3.12). Of 3,566 lettered items:

| Word limit | 200 | 300 | **400** | 500 | 600 | 800 | 1,000 |
|---|---|---|---|---|---|---|---|
| Items that fit whole | 84.7% | 90.9% | **94.2%** | 95.8% | 96.9% | 98.0% | 98.9% |

**Decision:** 400 words. Above that, each step adds little and costs more reading.

### 2.6 Number-word normalisation bug (Sat 09:47)

Unit tests found that number words outside a short list were misread. For example, "seventy-two (72)" became "70-72", and "three hundred sixty-five (365)" became "3 100 60-365". The bug also hit 48, 120 and 150000.

| | Result |
|---|---|
| Pieces whose keyword text changed | 272 of 7,755 |
| Search ranks on all three sets | unchanged |
| Questionnaire requests changed | 7 of 64: 4 same clauses in a new order, 3 swapped one uncited clause |
| Re-run of those 7 | $0.22. Six unchanged; **Q54 flipped** from conflict to covered (wrong; see 4.6) |

---

## 3. Search

Unless stated otherwise, every number here is free: the search runs locally.

### 3.1 Embedding model choice (Thu 20:01)

bge-large-en-v1.5 (1,024 dimensions) was chosen over bge-base, bge-small, nomic-embed and a paid API, as the most accurate free model whose 512-token limit fits our pieces. bge-reranker-v2-m3 was compared later (3.9). bge-small and bge-base were tested against it later (3.18).

### 3.2 First search test: which signals help? (Thu 22:15)

| | Meaning only | Keyword only | Meaning + keyword | Full design (+ policy match) |
|---|---|---|---|---|
| Hospice top 8 (15) | **14** | 13 | 13 | 13 |
| Hospice top 1 | **10** | 7 | 8 | 9 |
| ECM top 8 (12) | **8** | 5 | 8 | 8 |
| ECM top 1 | **4** | 3 | 3 | 3 |

ECM misses:
- **A38:** general appeal-notice clauses outranked the ECM one.
- **A35, A40:** two clauses full of "MCP" sat near the top of every ECM search.
- **A8:** the question lists many audiences.

For all expected gaps, the top results were related but none answered the question, which is the right behaviour.

### 3.3 Change 1: the program's policies first (Thu 22:26)

ECM policies take 3 of every 4 slots, and the fourth goes to the best clause from elsewhere.

| ECM rule | Before | Change 1 |
|---|---|---|
| A38 | not in top 50 | 9 |
| A35 | 13 | 11 |
| A40 | 13 | 14 |
| A8 | 12 | 15 |
| A36 (the 5-working-day conflict) | **3** | **8** |
| Top 8 (of 12) | 8 | 8 |

**No gain.** The misses came from the "MCP" wording, not from other policies crowding in.

### 3.4 The "MCP" rewrite (Thu 22:31)

"The MCP" becomes "CalOptima Health" before search.

| ECM top 8 (of 12) | Meaning only | Full design | Full design + change 1 |
|---|---|---|---|
| Before rewrite | 8 | 8 | 8 |
| **After rewrite** | **10** | **9** | **10** |

- MRR for full design + change 1: 0.39 → 0.53.
- A38 went to rank 1 with change 1.
- Hospice stayed at 13 of 15: Q6 and Q20 moved up, and Q25 fell from 9 to 18.

**Decision:** rewrite on by default.

### 3.5 Change 2: keyword weight (Thu 22:36)

Top 8, full design, change 1 off:

| Keyword weight | 1.0 (old) | 0.75 | **0.5** | 0.25 | 0 (off) |
|---|---|---|---|---|---|
| Hospice (15) | 13 | 13 | **14** | 14 | 13 |
| ECM (12) | 9 | 11 | **11** | 10 | 10 |
| A36 rank (exact-term case) | 4 | — | 5 | 12 | 27 |
| A38 rank | 42 | — | 26 | — | — |

**Decision:** 0.5. The plateau from 0.75 to 0.25 shows it is not fitted to one value, and turning keywords off buries A36, the most important conflict.

### 3.6 Following references one step (Thu 22:42)

For each top-8 clause that cites another policy, that policy's 2 best clauses are added, up to 4.

| | Hospice read | ECM read | Clauses read per question |
|---|---|---|---|
| Current | 14 | 11 | 8 |
| + follow references | 14 | 11 | 10–11 |
| + change 1 + follow references | — | 11 | 10.7 |

It never reached a clause the top 8 had missed. It also added near-answers: for A24 it pulled in "members may change PCP every 30 calendar days". **Decision:** off. It was later replaced by the second look (3.15), which follows a reference only when Reed asks.

### 3.7 Neighbouring clauses (Thu 22:50)

The clause before and after each top-8 clause is added, if it ranks in the top 50, up to 4.

| | Hospice read (15) | ECM read (12) | Clauses read |
|---|---|---|---|
| Current | 14 | 11 | 8 |
| **+ neighbours** | **15** | 11 | ~11.5 |
| + neighbours + references | 15 | 11 | ~14 |
| **Change 1 + neighbours** | — | **12** | 11.3 |
| Change 1 + neighbours + references | — | 12 | 13.7 |

- Q25 was fixed: III.B sits next to III.A.
- A36 was fixed with change 1: GG.1354 II.H, which points to GG.1508, comes in as a neighbour of II.G.
- On the 6 expected gaps, neighbours added 2 off-topic clauses. References added four ECM authorization clauses, which could tempt a false "covered".

### 3.8 Paraphrase check of the five versions (Thu 22:56)

| | Current | + neighbours | + nbrs + refs | Dept first + nbrs | Dept first + nbrs + refs |
|---|---|---|---|---|---|
| Top 8 (of 20) | 20 | 20 | 20 | 20 | 20 |
| Top 1 | 14 | 14 | 14 | 16* | 16* |
| Clauses read | 8 | 11.1 | 12.3 | 11.6 | 12.7 |

\*Uses the answer's department as the preferred list, so it is a best case.

Meaning-only search scored 17 of 20 here, so the keyword weight and the MCP rewrite also help on wording the tuning never saw. **Locked defaults (Thu 23:04):** neighbours on, references off, and the program's policies first for guide rules.

**Favouring GG.1503 for the questionnaire** (the only policy with "Hospice" in its title) made things worse: Q6 rank 6 → 12, Q25 13 → 15. The questionnaire runs without a program preference.

### 3.9 Rerankers (Thu 23:47 – Fri 10:29)

The cross-encoder bge-reranker-large re-scored the top 40:

| | Hospice | ECM | Paraphrase |
|---|---|---|---|
| Read: current / reranker alone / blended | 15 / 13 / 15 | 12 / 12 / 12 | 20 / 20 / 20 |
| MRR: current / reranker alone / blended | .71 / .57 / .69 | .57 / .80 / .78 | .81 / .88 / .87 |

- Speed: 30–45 seconds per question on CPU.
- Re-scoring 20 candidates was as accurate as 40, at 19–27 seconds.

bge-reranker-v2-m3 vs bge-reranker-large:

| | large | v2-m3 |
|---|---|---|
| Hospice top 8 | 15 | 14 |
| Hospice MRR | .68 | .74 |
| ECM MRR | .74 | .69 |
| Paraphrase MRR | .93 | .93 |

Final comparison, with neighbours on:

| Setting | Hospice read | ECM read | Time per question |
|---|---|---|---|
| **Hybrid + neighbours** | **15** | **12** | **under 1 s** |
| + reranker | 15 | 12 | 17–27 s |
| Each question part searched separately | 15 | 11 | 1–2 s |

The reranker would not have fixed the three questions later found wrong in full runs (Q20, Q25, Q55). **Decision:** no reranker. It moves the right clause up but never into what Reed reads, and it costs about 20 seconds per question. Searching parts separately is also off. The parts are used for the verdict instead.

### 3.10 Approximate index (HNSW) (Thu 23:46)

**Not built.** Exact cosine over 7,755 vectors takes milliseconds, and an approximate index can miss a clause.

### 3.11 One policy crowding out the rest (Fri 10:58–11:20)

In the first full run, **76%** of the clauses Reed read came from GG.1503. Two ideas were tried.

**A per-policy cap:**

| Cap per policy | Hospice read (15) | Average max clauses from one policy |
|---|---|---|
| **None** | **15** | 10.5 |
| 7 | 14 | 6.9 |
| 6 | 14 | 6.0 |
| 5 | 13 | 5.0 |

A "diversity" slot (the best clause from 3 other policies) found 1 of the 6 clauses missing from runs.

**A score threshold:** top fused scores sit in a narrow band (0.028–0.033), so no cut-off separates good from bad. The missed clauses ranked: Q5 14, Q14 14, Q6 15, Q2 21, Q25 > 60, Q9 > 60.

**Decision:** neither. For hospice questions, GG.1503 really is the right policy.

### 3.12 Small pieces vs overlapping windows, and reading whole items (Fri 12:52–13:50)

Windows are 400-word units with 200 words of overlap, used as the search unit. The alternative keeps small pieces for search and reads the whole lettered item (≤ 400 words) around each hit.

| | Hospice: current / windows | ECM: current / windows | Paraphrase: current / windows |
|---|---|---|---|
| Top 1 | **9** / 6 | 4 / **5** | **14** / 13 |
| Read | **15** / 14 | **10** / 9 | **20** / 18 |
| MRR | **.71** / .59 | .49 / **.54** | **.81** / .75 |
| Words read per question | **997** / 2,276 | **892** / 2,350 | **860** / 2,286 |

Small pieces plus whole items read 1,217 words per question, or 1,278 with the Policy ↔ Procedure link (ECM 1,204 / 1,524, paraphrase 1,163 / 1,438). Total right clauses read across the 47 questions: **45 vs 41**. A bug in HH.3020 III.C.3 was found and fixed along the way. The full-run comparison is in 5.2.

### 3.13 Definitions added to the search text (Fri 23:15)

| | Current | With definitions in the search text |
|---|---|---|
| Hospice read | **15** | 13 |
| Hospice top 1 | **9** | 6 |
| Hospice top 3 | **12** | 11 |
| Hospice top 8 | **14** | 13 |
| Hospice MRR | **.71** | .59 |
| ECM read | 10 | 10 |
| ECM top 1 | 4 | **6** |
| ECM MRR | .49 | **.63** |
| Paraphrase read | 20 | 20 |
| Paraphrase top 1 | **14** | 13 |
| Paraphrase MRR | **.81** | .76 |
| **All 47 read** | **45** | 43 |

**Decision:** off. Definitions are given to Reed for reading, not used for search.

### 3.14 Definitions as their own search items (Sat 00:01)

Similarity scores of definitions sit between 0.65 and 0.85:

| Cut-off | Definitions added | Questions affected | Quality |
|---|---|---|---|
| 0.75 | 47 | 23 | mostly noise |
| 0.78 | 11 | 9 | about half useful ("Payment", "NPI" were not) |
| 0.80 | 3 | 1 | useful |

**Decision:** off. The definitions that decide answers (Terminally Ill, Physician Services, Hospice Care) were already attached through the clauses.

### 3.15 Second look (Thu 23:16)

When Reed answers "not covered" but says a shown clause points to another policy, that policy is searched and its best 3 clauses are shown in a second request (at most 2 policies). It is kept. A bug where the second request dropped the first clauses was found and fixed before any billed run used it (Fri 14:29).

### 3.17 Reranker with neighbours, on LegalBench-RAG (Sun, free)

Section 3.9 tested the reranker without neighbours, while the app always adds neighbours. This run puts the two together, as `search.py` would: the reranker re-orders the top 20 or 40, and neighbours are then added from the re-ordered list. Every row with neighbours adds at most 4 pieces, so those rows read the same amount of text. Cross-encoder: bge-reranker-large, blended with the current rank unless marked "alone".

Recall@k, %:

| | k=1 | k=2 | k=4 | k=8 | k=16 | k=32 |
|---|---|---|---|---|---|---|
| Hybrid + policy match | 4.3 | 7.3 | 13.5 | 22.5 | 31.8 | 40.9 |
| + reranker top 40, no neighbours | 4.3 | 8.1 | 15.7 | 25.3 | 35.4 | 42.8 |
| **+ neighbours (current)** | **8.4** | 13.7 | 21.7 | 29.5 | 37.7 | 44.2 |
| + reranker top 20 + neighbours | 7.9 | **15.1** | **23.4** | 31.8 | 38.7 | 44.2 |
| + reranker top 40 + neighbours | 7.4 | 14.0 | 22.6 | **32.1** | **40.1** | **45.5** |
| + reranker top 40 alone + neighbours | 7.7 | 13.0 | 20.9 | 28.9 | 39.2 | 45.5 |

Difference from the current setting, in points, with a 95% interval from 5,000 paired bootstrap resamples of the questions (within each dataset):

| | k=4 | k=8 | k=16 |
|---|---|---|---|
| Reranker top 20 | +1.7 [−0.1, +3.5] | +2.3 [+0.8, +3.8] | +1.0 [+0.1, +1.9] |
| Reranker top 40 | +0.9 [−1.0, +2.7] | +2.7 [+1.0, +4.3]; 82 questions better, 42 worse | +2.3 [+1.1, +3.7] |

- **Where it helps (k=8):** cuad 27.5 → 32.5 and privacy_qa 40.5 → 44.8. contractnli is unchanged (46.7 → 46.6). maud gains a little (3.2 → 4.7).
- **Rank 1:** neighbours alone are better (8.4 vs 7.4).
- **Reranker order alone:** worse than blending it with the current rank.
- **Speed:** scoring the top 40 took about 31 seconds per question on CPU, in line with 3.9.

**Decision:** unchanged for now. On this outside benchmark, the reranker adds a small but real 2–3 points of recall at the depth Reed reads. It costs about 20–30 seconds per question, and on our own sets (3.9) it did not change what Reed reads. A possible use is full questionnaire runs, which run in the background; questions Alex waits on would stay without it.

### 3.18 Embedding model size: bge-small vs bge-base vs bge-large (Sun, free)

Section 3.1 chose bge-large by reputation; this run tests that choice. All three models were run on LegalBench-RAG with the same pieces, definitions and ranking; only the vectors differ. Keyword search does not use the model, so its row is the same for all three.

Recall@k, all 585 questions, %:

| Variant | Model | k=1 | k=2 | k=4 | k=8 | k=16 | k=32 | k=64 |
|---|---|---|---|---|---|---|---|---|
| Meaning only | small | 3.1 | 6.6 | 11.7 | 17.8 | 26.1 | 34.5 | 43.5 |
| | base | 4.4 | 8.1 | 14.2 | 21.1 | 30.8 | **40.6** | **49.1** |
| | large | 4.3 | **8.5** | **15.9** | **24.8** | **31.4** | 39.5 | 48.6 |
| Hybrid + policy match | small | 4.1 | 6.5 | 11.5 | 18.7 | 28.1 | 37.2 | 47.0 |
| | base | 4.2 | 7.3 | 12.4 | 20.4 | 31.3 | **41.1** | 51.2 |
| | large | 4.3 | 7.3 | **13.5** | **22.5** | **31.8** | 40.9 | **52.3** |
| **+ neighbours (the app)** | small | 7.1 | 12.1 | 19.0 | 26.3 | 33.3 | 40.3 | 47.0 |
| | base | **8.7** | **14.2** | 20.1 | 28.1 | 36.9 | 43.9 | 51.2 |
| | large | 8.4 | 13.7 | **21.7** | **29.5** | **37.7** | **44.2** | **52.3** |

Size and speed on this laptop's CPU (16 cores, PyTorch using 12 threads), on Readily's own texts. Queries: 100 hospice questions and ECM rule questions, 51 words on average, one at a time, as the app sends them. Passages: 512 policy clauses spread over the library, in batches of 16. One model per process.

| | small | base | large |
|---|---|---|---|
| Dimensions | 384 | 768 | 1,024 |
| Parameters | 33 M | 110 M | 335 M |
| On disk | 128 MB | 419 MB | 1,280 MB |
| Memory once loaded (with PyTorch) | 0.6 GB | 0.9 GB | 1.7 GB |
| Load time (files already cached by the OS) | 0.5 s | 0.9 s | 2.6 s |
| One question, median | 25 ms | 83 ms | 280 ms |
| One question, 95th percentile | 42 ms | 170 ms | 583 ms |
| Policy clauses per second | 29 | 8.5 | 2.4 |
| Whole library (7,755 clauses), estimated | 4 min | 15 min | 54 min |
| One stored vector (`vector(n)`, 4 bytes a dimension) | 1.5 KB | 3 KB | 4 KB |

- **Small:** worse at every depth, by 3 points at k=8 with neighbours.
- **Base vs large:** large leads at k=4–16, which includes k=8, the depth Reed reads (29.5 vs 28.1 with neighbours; 24.8 vs 21.1 on meaning alone). Base is level or slightly ahead only at k=1–2 and at k=32 and deeper, which the app does not use. No bootstrap was run on base vs large, so the 1.4-point gap at k=8 is not confirmed.
- **Cost of large:** about 3.4× slower per question than base, and 0.3 s per question is small next to Reed's answer, which takes tens of seconds. It is about 3.5× slower when embedding the library, which happens once per new clause, and the stored vectors keep it from being repeated. Large's vectors are already built for the whole library on Supabase; changing model would mean embedding everything again.

**Decision:** keep bge-large: bge-large-en-v1.5, 1,024 dimensions, loaded inside the app server (ARCHITECTURE.md section 13).

---

## 4. Verdicts (33/34-item verdict test)

### 4.1 Sonnet 5.5 vs Opus 5.5 (Thu 23:34, $2.17 for both)

| | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| Exact | **24** | 21 |
| Exact or acceptable | **28** | 26 |
| Yes/No agrees | **29** | 27 |
| False covered | 0 | 0 |

**Decision:** Sonnet. It is as accurate or better, at a lower price. A full Opus questionnaire run (about $2.40) was not made.

### 4.2 General-clause rule (Fri 09:18–09:32)

The rule: a clause for "all Members" counts for hospice members, with a flag.

| Prompt version | Exact | Acceptable | Yes/No | Cost |
|---|---|---|---|---|
| Original | 24 | 28 | 29 | — |
| v1: general-clause rule | 24 | 28 | 28 | $0.58 |
| v2: v1 + three added sentences | 22 | 26 | 27 | $0.62 |

### 4.3 Independent agent audit of the labels (Fri 09:54, free)

A separate agent re-checked the labels against the clauses. A36 changed from conflict to partial and A35 from covered to partial; A8, A12 and A13 were also revised. Re-scored on the corrected labels:

| Prompt version | Exact | Acceptable | Yes/No |
|---|---|---|---|
| Original | 25 | 28 | **30** |
| **v1** | **28** | **29** | 29 |
| v2 | 23 | 26 | 28 |

No run marked anything "covered" wrongly. The versions differ by a few items, and **a different set of items went wrong on each run**. The audit traced most of this to the split: Haiku split the same question differently on each run (H14 into 4, 4, then 3 parts; H55 into 3, 1, then 2). **Fix:** split each question once, store the parts with roles (demand / detail of N / follows from N), and attach the APL passage behind each question (Fri 09:57–10:38).

### 4.4 What Reed reads: whole items and the link (Sat 11:02)

| Setup | Right of 33 | Exact |
|---|---|---|
| Top 8 + neighbours (last test before this change, Fri 09:32, scored on the original labels) | 26 | 22 |
| **+ whole items + Policy ↔ Procedure link** | **30** | **29** |

Most of the gain came from reading whole items, not from prompt changes.

### 4.5 Strict vs lenient verdict mode (Sat 10:01–11:12)

Lenient mode allows up to 3 quotes per part, combined only from related clauses (checked in code), plus a split check and an effect-based "stricter" rule.

| | **Strict** | Lenient |
|---|---|---|
| Right (exact or acceptable) | **30/33** | 29/33 |
| Exact | **29** | 28 |
| False covered | 0 | 0 |
| Rejected quotes | 0 | 1 |
| Cost | **$1.03** | $1.30 |

- The two modes agreed on 30 of 33. Where they disagreed (H1, H47, A38), strict was right or acceptable each time.
- Both missed A17, H55 and H20:
  - **A17:** the label probably needs changing.
  - **H55:** the stored split asks the policy to *state* a rule it follows.
  - **H20:** a real miss.

**Decision:** strict in the app; lenient kept as an experiment. Lenient's effect-based "stricter" rule was moved into strict (4.6).

### 4.6 The "stricter" rule and Q54 (Sat 14:04–14:12, $0.08)

Q54 allows code 0657 for immediate need **or** missing skills. GG.1503 requires both. Two runs on the same clauses gave conflict, then covered. **Change:** stricter on the plan is met; stricter on members or providers is a conflict. H54 was added to the test (expected: conflict).

| | Before | After |
|---|---|---|
| Q54 | covered (wrong) | **conflict** |
| Q53 | conflict | partial (both "No") |

---

## 5. Full questionnaire runs (64 hospice questions, Sonnet 5.5)

Scores use the 17 hand-labelled questions. **C / P / X / N** = covered / partial / conflict / not covered.

| # | When | Setup | C / P / X / N | Exact (of 17) | Acceptable | False covered | Failed quotes | Words read | Cost |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Fri 10:38 | Top 8 + neighbours | 4 / 19 / 8 / 33 | 12 | 13 | 0 | 0 | ~1,000 | $1.18 |
| 2 | Fri 14:35 | **Small pieces + whole items + link** | 6 / 18 / 8 / 32 | **14** | — | 0 | 0 | ~1,300 | $1.26 |
| 3 | Fri 14:42 | Overlapping windows + neighbours | — | 13 | — | 0 | **2** (Q15, Q51) | ~2,200 | $1.47 |
| 4 | Fri 16:51 | #2 + purpose/legal-source/negation rule + definitions of question terms first | 8 / 21 / 8 / 27 | 14 | 15 | 0 | 0 | — | $1.33 |
| 5 | Sat 00:37 | #4 + AA.1000 glossary definitions | **7 / 21 / 8 / 28** | **15** | — | 0 | 0 | — | $2.10 |
| 6 | Sat 09:53 | 7 questions after the number-word fix | Q54 → covered (wrong) | — | — | — | — | — | $0.22 |
| 7 | Sat 14:12 | Q53, Q54 after the "stricter" rule | Q54 conflict, Q53 partial | — | — | — | — | — | $0.08 |

The Haiku split for the questionnaire (53 questions, then all 64) cost about $0.02 in total.

### 5.1 Run 1 findings

- 4 Yes answers.
- Haiku's parts: 153 demand / 19 detail / 5 follows.
- 8 of the 64 questions refer to lists that exist only in the APL ("the listed hospice services"). This led to attaching the APL passage behind each question (`apl.py`).

### 5.2 Run 2 vs Run 3: small pieces won

Run 2 fixed two questions against the key (Q5 not covered → covered, Q47 partial → covered) and left Q20, Q25 and Q55 wrong. Windows read 70% more words, cost more, and produced 2 quotes that failed the check. **Locked in:** small pieces + whole items + link.

### 5.3 Run 4: what the new rule changed

The rule: a purpose or legal source in the question need not be in the policy; the same duty stated as a negation counts; definitions can be quoted.

| Changed | Note |
|---|---|
| Q15 partial → covered | |
| Q25 not covered → partial | |
| Q26, Q61, Q63 → partial | |
| Q20 → conflict | |
| Q53 → partial | |
| Q47 → partial | |
| Unchanged | Q7, Q16, Q22, Q59, Q64 |
| Q62 | A search miss: the answer, III.A, sits at rank 11 |

18 of the 64 questions contain purpose or legal-source wording.

### 5.4 Run 5: what the glossary changed (7 verdicts)

| Question | Before → after | Judgement |
|---|---|---|
| Q47 | partial → covered | right |
| Q20 | conflict → not covered | |
| Q23 | conflict → not covered | |
| Q48 | not covered → conflict | |
| Q53 | partial → conflict | later partial (run 7) |
| Q4 | covered → partial | questionable |
| Q36 | covered → partial | probably wrong |

### 5.5 Test_dummy: the same questionnaire uploaded again on the live site (Sat 17:53–18:11)

| | Result |
|---|---|
| Answers matching the original | **51 of 64** |
| Answers that differ | 13 |
| Yes/No flips | 4 |

Causes:
1. The upload had **no APL attached**, so Reed lacked the APL passages.
2. The upload used **newly made part splits**, not the stored ones. On Q32 and Q34 the new "Yes" is probably right.
3. **Run-to-run variance**, as on Q40.

This led to a warning when a questionnaire is uploaded without its APL (Sat 18:20).

---

## 6. Guide-updates check (ECM, "Updated January 2026")

| Run | When | Rules | Covered | Partial | Conflict | Not covered | Gaps shown | Cost |
|---|---|---|---|---|---|---|---|---|
| Gap tier | Fri 17:04 | 70 | 26 | 8 | 2 | 34 | 44 | $1.41 |
| Gap tier + glossary | Sat 00:12 | 70 | 28 | 6 | 3 | 33 | **42** | $4.22 for all 121 |
| Recommended + glossary | Sat 00:12 | 51 | 8 | 4 | 0 | 39 | 43 "not adopted" | (included above) |

The glossary run was estimated at $2.70 but cost $4.22: about 12,700 input tokens per check across 140 calls, because the definitions made each request longer.

### 6.1 First run findings (Fri 17:04)

- 11 of the 12 labelled ECM items were right. A40 was missed.
- Gaps by policy: GG.1354 22, GG.1356 12.
- Conflicts: IV.7.B.1 (CCS) and VI.fig2.10 (TCM).
- All 9 streamlined-authorization rules came back not covered. The policies never use the term "streamlined" (or "presumptive").
- "Transitional Rent" appears in no Medi-Cal policy. The retired term "High Utilizer" is still used.

### 6.2 What the glossary changed (5 gap-tier verdicts)

| Rule | Before → after |
|---|---|
| A39 | partial → covered |
| A41 | not covered → covered |
| IV.0.3 | not covered → conflict |
| IV.1.C.cs.3 | partial → conflict |
| IV.7.B.1 | conflict → not covered |

Three of these (IV.0.3, IV.1.C.cs.3, IV.7.B.1) have not been checked by hand yet.

---

## 7. Upload and policy-change checks (Sat, free)

| Check | Result |
|---|---|
| Changed policy (GG.1503 edited from 30 to 15 days, uploaded as a replacement) | 1 of 46 clauses changed; 60 stored answers marked as relying on it |
| Policies tab browser checks | 40 passed |
| Questionnaire tab browser checks | 19, then 24, then 26 passed |
| Picture/diagram warning on the 373 source PDFs | None flagged, including 14 known-difficult P&Ps |
| Unit tests | 70 → 85 → 99 → 106 → 112 → 129 → **132** passing |

---

## 8. Spend

| What | Cost |
|---|---|
| Section VIII extraction, Opus 5.5 (Run A, Run B, fix) | $4.90 |
| Verdict tests (Sonnet vs Opus, prompt versions, strict vs lenient) | $5.69 |
| Questionnaire splits (Haiku) | $0.02 |
| Full and partial questionnaire runs | $7.64 |
| ECM extraction | $0.49 |
| ECM checks | $5.64 |
| **Total** | **about $24.40** |

Everything after Thursday afternoon is logged per call in `data/llm/ledger.jsonl` ($19.47 over 949 calls: Sonnet $17.85, Opus $1.60, Haiku $0.02). Runs made on the live site, such as Test_dummy, are logged in the live site's own ledger and are not included above.
