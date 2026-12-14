-- The search database: what Reed searches, an index of the main database's policy library.
--
-- Applied by readily/db.py to schema "search" (SEARCH_DATABASE_URL: the main database itself or
-- another one). Nothing here is the only copy of anything: readily/search_db.py fills it from the main
-- database (rebuild), keeps it in step through main's outbox (sync) and compares the two (check).
-- Only current policy versions are indexed, and each row keeps the main database's id, so a result is
-- read from the main database by that id.
--
--   indexed             the policy versions indexed: one per policy code
--   policy_summaries    one row per indexed policy: the vector of what it is about (picks policies)
--   policy_clauses      one row per clause or table: its context_text's vector
--   policy_glossary     one row per entry of a policy's glossary: "term: definition" and its vector
--   glossary_wordings   one row per distinct "term: definition": the unit definitions are ranked by
--                       (a wording in five policies' glossaries is one definition, counted once)
--
-- Deleting a version's row in indexed deletes its rows in the other tables, and their keyword counts;
-- a wording goes when no glossary entry has it any more.
--
-- Guide rules and APL passages are not here: they are what Reed checks, not what it searches.
--
-- Keyword search is BM25, Lucene variant, k1 = 1.5, b = 0.75 (as search.py's bm25s), computed from
-- stored counts, one scope per searched unit: bm25_docs (each unit's length in tokens), bm25_postings
-- (how often each token occurs in each unit), bm25_terms (in how many units each token occurs) and
-- bm25_corpus (units and total length). Tokens come from Readily's tokeniser (readily/textnorm.py),
-- in Python, for rows and questions alike. Triggers keep bm25_terms and bm25_corpus, so they always
-- agree with the units.
--
-- Meaning search is pgvector, cosine distance over bge-large-en-v1.5 vectors. Clauses: an HNSW index
-- (m = 16, ef_construction = 64) read with ef_search = 400 (set by rank_clauses). On LegalBench-RAG
-- that returned 100% of the exact top 64 and 99.8% of the exact top 200 (docs/EXPERIMENTS.md 3.10).
-- Policy summaries and glossary entries are few and are compared exactly.
--
-- The ranking functions (rank_clauses, rank_glossary) do in SQL what search.py does in memory:
-- reciprocal rank fusion of meaning and keyword ranks, with search.py's weights passed in by the caller.

-- ------------------------------------------------------------------------------------- pgvector
-- In its own schema (as Supabase installs extensions), added to search_path for the rest of this file;
-- the functions keep that search_path (SET search_path FROM CURRENT).
DO $$
DECLARE
    s text;
    v text;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
        CREATE SCHEMA IF NOT EXISTS extensions;
        CREATE EXTENSION vector SCHEMA extensions;
    END IF;
    SELECT n.nspname, e.extversion INTO s, v
      FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace WHERE e.extname = 'vector';
    IF string_to_array(split_part(v, '-', 1), '.')::int[] < ARRAY[0, 5, 0] THEN
        RAISE EXCEPTION 'pgvector % is installed; HNSW needs 0.5.0 or later', v;
    END IF;
    PERFORM set_config('search_path', current_setting('search_path') || ', ' || quote_ident(s), true);
END $$;

-- ------------------------------------------------------------------------------------- what is indexed
CREATE TABLE meta (
    key     text PRIMARY KEY,
    value   text NOT NULL
);
INSERT INTO meta VALUES ('model', 'BAAI/bge-large-en-v1.5'), ('dims', '1024');

CREATE TABLE indexed (
    policy_id   bigint PRIMARY KEY,         -- policies.id in main
    code        text NOT NULL UNIQUE,       -- GG.1503: one version of each indexed
    version     integer NOT NULL CHECK (version > 0),
    indexed_at  timestamptz NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------------------------------- vectors
CREATE TABLE policy_summaries (
    policy_id           bigint PRIMARY KEY REFERENCES indexed ON DELETE CASCADE,
    code                text NOT NULL UNIQUE,
    title               text NOT NULL,
    folder              text NOT NULL,
    lines_of_business   text[] NOT NULL DEFAULT '{}',
    in_scope            boolean NOT NULL,
    text_sha            text NOT NULL,      -- policies.summary_sha: its key in main's embeddings
    vec                 vector(1024) NOT NULL
);

CREATE TABLE policy_clauses (
    id          bigint PRIMARY KEY,         -- policy_clauses.id in main
    policy_id   bigint NOT NULL REFERENCES indexed ON DELETE CASCADE,
    code        text NOT NULL,              -- GG.1503
    piece_id    text NOT NULL,              -- GG.1503:II.D
    ord         integer NOT NULL,           -- order in the policy: neighbours are ord - 1 and ord + 1
    section     text NOT NULL,              -- ... in the same section
    text_sha    text NOT NULL,              -- embed_sha: context_text's key in main's embeddings
    vec         vector(1024) NOT NULL,
    UNIQUE (policy_id, ord)
);
CREATE INDEX policy_clauses_vec ON policy_clauses USING hnsw (vec vector_cosine_ops) WITH (m = 16, ef_construction = 64);

CREATE TABLE glossary_wordings (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- its keyword counts' id
    text_sha    text NOT NULL UNIQUE        -- "term: definition"'s key in main's embeddings
);

CREATE TABLE policy_glossary (
    id          bigint PRIMARY KEY,         -- policy_glossary.id in main
    policy_id   bigint NOT NULL REFERENCES indexed ON DELETE CASCADE,
    code        text NOT NULL,
    ord         integer NOT NULL,
    term        text NOT NULL,
    text_sha    text NOT NULL REFERENCES glossary_wordings (text_sha),
    vec         vector(1024) NOT NULL,      -- the same for every entry of a wording
    UNIQUE (policy_id, ord)
);
CREATE INDEX policy_glossary_text ON policy_glossary (text_sha);

-- ------------------------------------------------------------------------------------- keyword counts
CREATE DOMAIN bm25_scope AS text CHECK (VALUE IN ('clause', 'summary', 'glossary'));

CREATE TABLE bm25_docs (
    scope   bm25_scope NOT NULL,
    id      bigint NOT NULL,                -- clause: policy_clauses.id; summary: policy_id;
    len     integer NOT NULL CHECK (len >= 0),   -- glossary: glossary_wordings.id
    PRIMARY KEY (scope, id)
);

CREATE TABLE bm25_postings (
    scope   bm25_scope NOT NULL,
    term    text NOT NULL,
    id      bigint NOT NULL,
    tf      integer NOT NULL CHECK (tf > 0),
    PRIMARY KEY (scope, term, id)
);
CREATE INDEX bm25_postings_row ON bm25_postings (scope, id);

CREATE TABLE bm25_terms (
    scope   bm25_scope NOT NULL,
    term    text NOT NULL,
    df      integer NOT NULL CHECK (df > 0),
    PRIMARY KEY (scope, term)
);

CREATE TABLE bm25_corpus (
    scope       bm25_scope PRIMARY KEY,
    n           bigint NOT NULL CHECK (n >= 0),
    total_len   bigint NOT NULL CHECK (total_len >= 0)
);

-- One writer at a time: the counts are summed, and two writers adding the same terms would deadlock.
CREATE FUNCTION bm25_lock() RETURNS void LANGUAGE sql AS $$
    SELECT pg_advisory_xact_lock(hashtext('readily.search.bm25'))
$$;

CREATE FUNCTION bm25_terms_add() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    PERFORM bm25_lock();
    INSERT INTO bm25_terms AS t (scope, term, df)
    SELECT scope, term, count(*) FROM new_rows GROUP BY scope, term
    ON CONFLICT (scope, term) DO UPDATE SET df = t.df + excluded.df;
    RETURN NULL;
END $$;

CREATE FUNCTION bm25_terms_remove() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    PERFORM bm25_lock();
    -- first the terms no unit has any more, then the others (in this order, so none is counted twice)
    DELETE FROM bm25_terms t
     USING (SELECT scope, term, count(*) AS n FROM old_rows GROUP BY scope, term) g
     WHERE t.scope = g.scope AND t.term = g.term AND t.df <= g.n;
    UPDATE bm25_terms t SET df = t.df - g.n
      FROM (SELECT scope, term, count(*) AS n FROM old_rows GROUP BY scope, term) g
     WHERE t.scope = g.scope AND t.term = g.term;
    RETURN NULL;
END $$;

CREATE FUNCTION bm25_corpus_add() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    PERFORM bm25_lock();
    INSERT INTO bm25_corpus AS c (scope, n, total_len)
    SELECT scope, count(*), sum(len) FROM new_rows GROUP BY scope
    ON CONFLICT (scope) DO UPDATE SET n = c.n + excluded.n, total_len = c.total_len + excluded.total_len;
    RETURN NULL;
END $$;

CREATE FUNCTION bm25_corpus_remove() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    PERFORM bm25_lock();
    UPDATE bm25_corpus c SET n = c.n - g.n, total_len = c.total_len - g.total_len
      FROM (SELECT scope, count(*) AS n, sum(len) AS total_len FROM old_rows GROUP BY scope) g
     WHERE c.scope = g.scope;
    RETURN NULL;
END $$;

CREATE FUNCTION refuse_update() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '%: rows are added and deleted, never changed', TG_TABLE_NAME;
END $$;

CREATE TRIGGER bm25_postings_added AFTER INSERT ON bm25_postings
    REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_terms_add();
CREATE TRIGGER bm25_postings_removed AFTER DELETE ON bm25_postings
    REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_terms_remove();
CREATE TRIGGER bm25_postings_fixed BEFORE UPDATE ON bm25_postings
    FOR EACH ROW EXECUTE FUNCTION refuse_update();
CREATE TRIGGER bm25_docs_added AFTER INSERT ON bm25_docs
    REFERENCING NEW TABLE AS new_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_corpus_add();
CREATE TRIGGER bm25_docs_removed AFTER DELETE ON bm25_docs
    REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_corpus_remove();
CREATE TRIGGER bm25_docs_fixed BEFORE UPDATE ON bm25_docs
    FOR EACH ROW EXECUTE FUNCTION refuse_update();

-- A unit leaving takes its keyword counts with it (also when indexed cascades).
CREATE FUNCTION bm25_forget() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    IF TG_ARGV[0] = 'summary' THEN
        DELETE FROM bm25_postings p USING old_rows o WHERE p.scope = 'summary' AND p.id = o.policy_id;
        DELETE FROM bm25_docs d USING old_rows o WHERE d.scope = 'summary' AND d.id = o.policy_id;
    ELSE
        DELETE FROM bm25_postings p USING old_rows o WHERE p.scope = TG_ARGV[0] AND p.id = o.id;
        DELETE FROM bm25_docs d USING old_rows o WHERE d.scope = TG_ARGV[0] AND d.id = o.id;
    END IF;
    RETURN NULL;
END $$;

-- A wording no glossary entry has any more goes (and with it, its keyword counts).
CREATE FUNCTION glossary_wordings_forget() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    DELETE FROM glossary_wordings w
     USING (SELECT DISTINCT text_sha FROM old_rows) o
     WHERE w.text_sha = o.text_sha
       AND NOT EXISTS (SELECT 1 FROM policy_glossary g WHERE g.text_sha = w.text_sha);
    RETURN NULL;
END $$;

CREATE TRIGGER policy_summaries_bm25 AFTER DELETE ON policy_summaries
    REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_forget('summary');
CREATE TRIGGER policy_clauses_bm25 AFTER DELETE ON policy_clauses
    REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_forget('clause');
CREATE TRIGGER policy_glossary_wordings AFTER DELETE ON policy_glossary
    REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION glossary_wordings_forget();
CREATE TRIGGER glossary_wordings_bm25 AFTER DELETE ON glossary_wordings
    REFERENCING OLD TABLE AS old_rows FOR EACH STATEMENT EXECUTE FUNCTION bm25_forget('glossary');

CREATE TRIGGER indexed_fixed BEFORE UPDATE ON indexed FOR EACH ROW EXECUTE FUNCTION refuse_update();
CREATE TRIGGER policy_summaries_fixed BEFORE UPDATE ON policy_summaries FOR EACH ROW EXECUTE FUNCTION refuse_update();
CREATE TRIGGER policy_clauses_fixed BEFORE UPDATE ON policy_clauses FOR EACH ROW EXECUTE FUNCTION refuse_update();
CREATE TRIGGER policy_glossary_fixed BEFORE UPDATE ON policy_glossary FOR EACH ROW EXECUTE FUNCTION refuse_update();
CREATE TRIGGER glossary_wordings_fixed BEFORE UPDATE ON glossary_wordings FOR EACH ROW EXECUTE FUNCTION refuse_update();

-- ------------------------------------------------------------------------------------- search
-- BM25 of every unit of a scope that shares a token with the question, best first (at most `depth`
-- units; NULL: all). toks: the question's tokens; one given twice counts twice, as in bm25s.
CREATE FUNCTION bm25(p_scope text, toks text[], depth integer DEFAULT 200,
                     k1 float8 DEFAULT 1.5, b float8 DEFAULT 0.75)
RETURNS TABLE (id bigint, score float8, r bigint)
LANGUAGE sql STABLE SET search_path FROM CURRENT AS $$
    SELECT x.id, x.score, row_number() OVER (ORDER BY x.score DESC, x.id) FROM (
        SELECT p.id, sum(q.n * ln(1 + (c.n::float8 - t.df + 0.5) / (t.df + 0.5))
                         * p.tf / (p.tf + k1 * (1 - b + b * d.len / (c.total_len::float8 / c.n)))) AS score
          FROM (SELECT term, count(*) AS n FROM unnest(toks) AS term GROUP BY term) q
          JOIN bm25_terms t ON t.scope = p_scope AND t.term = q.term
          JOIN bm25_postings p ON p.scope = p_scope AND p.term = q.term
          JOIN bm25_docs d ON d.scope = p_scope AND d.id = p.id
          JOIN bm25_corpus c ON c.scope = p_scope
         GROUP BY p.id
         ORDER BY score DESC, p.id
         LIMIT depth) x
     WHERE x.score > 0
$$;

-- Clauses for a question, ranked as search.py ranks them (Searcher._order, mode "hybrid"):
--   score = rrf(meaning rank) + kw_weight * rrf(keyword rank) + policy_weight * rrf(policy rank)
-- where rrf(r) = 1 / (rrf_k + r) for the top `depth` of each ranking and 0 below, and the policy
-- rank orders the policies by rrf(summary meaning rank) + rrf(summary keyword rank).
-- q: the question's vector (with the model's query prefix); toks: its tokens. only_policies: keep
-- only these policies' clauses (ranked among all, as search.py's `policies`; their clauses no
-- ranking reaches follow with score 0, in document order). Returns the best n.
CREATE FUNCTION rank_clauses(q vector, toks text[], n integer DEFAULT 200,
                             kw_weight float8 DEFAULT 0.5, policy_weight float8 DEFAULT 0.5,
                             rrf_k integer DEFAULT 60, depth integer DEFAULT 200,
                             only_policies bigint[] DEFAULT NULL)
RETURNS TABLE (id bigint, policy_id bigint, score float8,
               meaning_rank bigint, keyword_rank bigint, policy_rank bigint)
LANGUAGE sql STABLE SET search_path FROM CURRENT SET hnsw.ef_search = 400 AS $$
    WITH dense AS (
        SELECT x.id, row_number() OVER (ORDER BY x.d, x.id) AS r FROM (
            SELECT c.id, c.vec <=> q AS d FROM policy_clauses c ORDER BY c.vec <=> q LIMIT depth) x
         WHERE x.d < 1),
    kw AS (SELECT b.id, b.r FROM bm25('clause', toks, depth) b),
    pdense AS (
        SELECT x.policy_id AS id, row_number() OVER (ORDER BY x.d, x.policy_id) AS r FROM (
            SELECT s.policy_id, s.vec <=> q AS d FROM policy_summaries s
             ORDER BY d, s.policy_id LIMIT depth) x
         WHERE x.d < 1),
    pkw AS (SELECT b.id, b.r FROM bm25('summary', toks, depth) b),
    pol AS (
        SELECT y.id, row_number() OVER (ORDER BY y.s DESC, y.id) AS r FROM (
            SELECT coalesce(a.id, b.id) AS id,
                   coalesce(1.0::float8 / (rrf_k + a.r), 0) + coalesce(1.0::float8 / (rrf_k + b.r), 0) AS s
              FROM pdense a FULL JOIN pkw b ON a.id = b.id
             ORDER BY s DESC, id LIMIT depth) y),
    cand AS (
        SELECT dense.id FROM dense
        UNION SELECT kw.id FROM kw
        UNION SELECT c.id FROM policy_clauses c JOIN pol ON pol.id = c.policy_id
        UNION SELECT c.id FROM policy_clauses c WHERE c.policy_id = ANY(only_policies))
    SELECT c.id, c.policy_id,
           coalesce(1.0::float8 / (rrf_k + a.r), 0) + kw_weight * coalesce(1.0::float8 / (rrf_k + b.r), 0)
             + policy_weight * coalesce(1.0::float8 / (rrf_k + m.r), 0) AS score,
           a.r, b.r, m.r
      FROM cand
      JOIN policy_clauses c ON c.id = cand.id
      LEFT JOIN dense a ON a.id = c.id
      LEFT JOIN kw b ON b.id = c.id
      LEFT JOIN pol m ON m.id = c.policy_id
     WHERE only_policies IS NULL OR c.policy_id = ANY(only_policies)
     ORDER BY score DESC, c.policy_id, c.ord
     LIMIT n
$$;

-- Definitions for a question, ranked as search.py ranks its definitions index (one unit per wording):
--   score = rrf(meaning rank) + kw_weight * rrf(keyword rank)
-- A wording found in several policies is one result (ids: every policy entry with it), ranked once.
-- Meaning is compared exactly (every entry; the entries of a wording share its vector).
-- meaning: cosine similarity, for the caller's floor (search.py's DEF_MIN_MEANING).
CREATE FUNCTION rank_glossary(q vector, toks text[], n integer DEFAULT 20,
                              kw_weight float8 DEFAULT 0.5, rrf_k integer DEFAULT 60,
                              depth integer DEFAULT 200)
RETURNS TABLE (text_sha text, ids bigint[], score float8, meaning float8,
               meaning_rank bigint, keyword_rank bigint)
LANGUAGE sql STABLE SET search_path FROM CURRENT AS $$
    WITH dense AS (
        SELECT x.text_sha, row_number() OVER (ORDER BY x.d, x.text_sha) AS r FROM (
            SELECT g.text_sha, min(g.vec <=> q) AS d FROM policy_glossary g
             GROUP BY g.text_sha ORDER BY d, g.text_sha LIMIT depth) x
         WHERE x.d < 1),
    kw AS (
        SELECT w.text_sha, b.r FROM bm25('glossary', toks, depth) b JOIN glossary_wordings w ON w.id = b.id),
    ranked AS (
        SELECT coalesce(a.text_sha, b.text_sha) AS text_sha,
               coalesce(1.0::float8 / (rrf_k + a.r), 0) + kw_weight * coalesce(1.0::float8 / (rrf_k + b.r), 0) AS score,
               a.r AS meaning_rank, b.r AS keyword_rank
          FROM dense a FULL JOIN kw b ON a.text_sha = b.text_sha
         ORDER BY score DESC, text_sha LIMIT n)
    SELECT r.text_sha, array_agg(g.id ORDER BY g.id), r.score,
           1 - (min(g.vec <=> q))::float8, r.meaning_rank, r.keyword_rank
      FROM ranked r JOIN policy_glossary g ON g.text_sha = r.text_sha
     GROUP BY r.text_sha, r.score, r.meaning_rank, r.keyword_rank
     ORDER BY r.score DESC, r.text_sha
$$;

-- ------------------------------------------------------------------------------------- access
-- Supabase gives its API roles access to new objects; this index is read by the app server only.
DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON SCHEMA %I FROM %I', current_schema(), r);
            EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA %I FROM %I', current_schema(), r);
            EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA %I FROM %I', current_schema(), r);
            EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA %I FROM %I', current_schema(), r);
        END IF;
    END LOOP;
END $$;
