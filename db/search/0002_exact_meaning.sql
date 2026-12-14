-- Meaning search compares the question with every clause vector: exact, as search.py does over the files.
--
-- 0001 built an approximate index (HNSW) on policy_clauses.vec. Measured on the 223 searches the app
-- makes (search_parity.py), it left out at least one clause of the meaning top 200 in 120 of them
-- (usually one ranked 150-200, some near 100), which moved other clauses' ranks and changed what Reed
-- reads in 8 first searches. Without it rank_clauses scans all vectors: about 150 ms a search instead of
-- 130 ms at 7,755 clauses, and the same meaning ranking as the files. rank_clauses' hnsw.ef_search
-- setting now has no effect.
DROP INDEX policy_clauses_vec;
