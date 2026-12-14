-- The main database, part 2: the documents checked against the policy library.
--
-- Applied by readily/db.py after 0001, in the same schema (names unqualified, as there). Each kind of
-- document has a parent table, one row per version of the document (at most one current row per
-- code, old versions kept), and a table of its items:
--
--   documents               APLs and other regulatory documents   document_passages     their text
--   questionnaires          a questionnaire (DHCS hospice ...)    questionnaire_questions
--   guides                  a guide edition (ECM, January 2026)   guide_rules           its rules only
--
-- Reed's answer to a question and its status for a guide rule live on that question's or rule's row,
-- with Alex's notes and her own answer when she changes Reed's. When either is changed, the row as it
-- was is written to journal first (a trigger, so no code path can skip it). When a policy version a
-- row cites stops being current, the row is flagged needs_recheck (a trigger on policies).
--
-- What Reed cited is kept as numbers (policies_used: "GG.1503 III.A.2", "GG.1503 definition: Terminally
-- Ill") and as the exact rows (clause_ids into policy_clauses, glossary_ids into policy_glossary), so an
-- answer still names what Reed read after the policy is replaced.

CREATE DOMAIN verdict AS text CHECK (VALUE IN ('covered', 'partial', 'not_covered', 'conflict'));
CREATE DOMAIN rule_status AS text CHECK (VALUE IN ('in_policy', 'partly', 'not_in_policy', 'conflict'));
CREATE DOMAIN yes_no AS text CHECK (VALUE IN ('Yes', 'No'));
CREATE DOMAIN doc_status AS text CHECK (VALUE IN ('current', 'superseded', 'retired'));

-- ------------------------------------------------------------------------------------- documents

CREATE TABLE documents (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind            text NOT NULL,                  -- APL
    code            text NOT NULL,                  -- APL 25-008
    version         integer NOT NULL CHECK (version > 0),
    status          doc_status NOT NULL,
    title           text NOT NULL,                  -- Hospice Services And Medi-Cal Managed Care
    issuer          text,                           -- DHCS
    issued          date,
    pages           integer CHECK (pages > 0),
    supersedes      text[] NOT NULL DEFAULT '{}',   -- the codes it replaces
    footnotes       jsonb NOT NULL DEFAULT '{}',    -- number -> text
    file_name       text,
    file_sha256     text CHECK (file_sha256 ~ '^[0-9a-f]{64}$'),
    note            text NOT NULL DEFAULT '',
    added_at        timestamptz NOT NULL DEFAULT now(),
    added_by        text NOT NULL,
    UNIQUE (code, version)
);
CREATE UNIQUE INDEX documents_one_current ON documents (code) WHERE status = 'current';

CREATE TABLE document_passages (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id     bigint NOT NULL REFERENCES documents,
    ord             integer NOT NULL,               -- order in the document
    kind            text NOT NULL CHECK (kind IN ('heading', 'paragraph', 'item')),
    heading         text NOT NULL DEFAULT '',       -- the section it sits in: I. General
    text            text NOT NULL,
    page_start      integer NOT NULL CHECK (page_start > 0),
    page_end        integer NOT NULL,
    embed_sha       text GENERATED ALWAYS AS (text_sha(text)) STORED,   -- its key in embeddings
    UNIQUE (document_id, ord),
    CHECK (page_end >= page_start)
);

-- ------------------------------------------------------------------------------------- questionnaires

CREATE TABLE questionnaires (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code            text NOT NULL,                  -- dhcs-hospice-apl25-008
    version         integer NOT NULL CHECK (version > 0),
    status          doc_status NOT NULL,
    title           text NOT NULL,
    issuer          text,                           -- DHCS
    apl_id          bigint REFERENCES documents,    -- the APL its questions come from
    plan_name       text,                           -- CalOptima Health
    county          text,                           -- Orange
    file_name       text,                           -- the fillable form
    file_sha256     text CHECK (file_sha256 ~ '^[0-9a-f]{64}$'),
    form_map        jsonb,                          -- where each answer goes on the form
    note            text NOT NULL DEFAULT '',
    added_at        timestamptz NOT NULL DEFAULT now(),
    added_by        text NOT NULL,
    UNIQUE (code, version)
);
CREATE UNIQUE INDEX questionnaires_one_current ON questionnaires (code) WHERE status = 'current';

CREATE TABLE questionnaire_questions (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    questionnaire_id    bigint NOT NULL REFERENCES questionnaires,
    n                   integer NOT NULL CHECK (n > 0),     -- 1 .. 64
    text                text NOT NULL,                  -- Does the P&P state ...?
    reference           text,                           -- APL 25-008, page 1
    passage_ids         bigint[] NOT NULL DEFAULT '{}', -- the APL passages the question comes from
    parts               jsonb,                          -- the question split into its requirements
    -- Reed's answer
    reed_answer         yes_no,
    reed_verdict        verdict,
    reed_explanation    text,
    policies_used       text[] NOT NULL DEFAULT '{}',   -- GG.1503 III.A.2, GG.1503 definition: Hospice Care
    clause_ids          bigint[] NOT NULL DEFAULT '{}', -- those clauses' rows (exact versions)
    glossary_ids        bigint[] NOT NULL DEFAULT '{}', -- the definitions' rows (exact versions)
    answered_at         timestamptz,
    model               text,
    cost_usd            numeric(10, 5),
    needs_recheck       boolean NOT NULL DEFAULT false, -- a policy it cites is no longer current
    -- Alex
    alex_answer         yes_no,                         -- only when she changes Reed's
    alex_notes          text NOT NULL DEFAULT '',
    reviewed_at         timestamptz,
    reviewed_by         text,
    UNIQUE (questionnaire_id, n),
    CHECK ((reed_verdict IS NULL) = (answered_at IS NULL)),
    CHECK ((reviewed_at IS NULL) = (reviewed_by IS NULL))
);
CREATE INDEX questionnaire_questions_clauses ON questionnaire_questions USING gin (clause_ids);
CREATE INDEX questionnaire_questions_glossary ON questionnaire_questions USING gin (glossary_ids);

-- ------------------------------------------------------------------------------------- guides

CREATE TABLE guides (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code            text NOT NULL,                  -- ecm-2026-01
    version         integer NOT NULL CHECK (version > 0),
    status          doc_status NOT NULL,
    title           text NOT NULL,                  -- DHCS ECM Policy Guide (January 2026)
    program         text,                           -- ECM
    pages           integer CHECK (pages > 0),
    marker          text,                           -- Updated January 2026: what the rules came from
    file_name       text,
    file_sha256     text CHECK (file_sha256 ~ '^[0-9a-f]{64}$'),
    note            text NOT NULL DEFAULT '',
    added_at        timestamptz NOT NULL DEFAULT now(),
    added_by        text NOT NULL,
    UNIQUE (code, version)
);
CREATE UNIQUE INDEX guides_one_current ON guides (code) WHERE status = 'current';

CREATE TABLE guide_rules (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    guide_id            bigint NOT NULL REFERENCES guides,
    key                 text NOT NULL,                  -- VIII.referrals.A3
    ord                 integer NOT NULL,
    section             text NOT NULL,                  -- VIII.referrals
    section_title       text,                           -- ECM referrals for Members
    actor               text,                           -- MCP
    strength            text,                           -- must, should, may, must_not ...
    type                text,                           -- pp_requirement, operational, ...
    tier                text,                           -- gap, recommended, context
    obligation          text NOT NULL,                  -- the guide's wording: what is embedded
    question            text,                           -- what Reed checks the P&Ps for
    elements            text[] NOT NULL DEFAULT '{}',
    scope               text,
    dates               jsonb NOT NULL DEFAULT '[]',
    aliases             text[] NOT NULL DEFAULT '{}',
    review_flags        jsonb NOT NULL DEFAULT '[]',
    source_ids          text[] NOT NULL DEFAULT '{}',   -- the guide sentences: p99.s06
    source_text         text NOT NULL,                  -- their words, to quote the guide
    pages               integer[] NOT NULL DEFAULT '{}',
    embed_sha           text GENERATED ALWAYS AS (text_sha(obligation)) STORED,
    -- Reed's status
    reed_status         rule_status,
    reed_explanation    text,
    policies_used       text[] NOT NULL DEFAULT '{}',
    clause_ids          bigint[] NOT NULL DEFAULT '{}',
    glossary_ids        bigint[] NOT NULL DEFAULT '{}',
    checked_at          timestamptz,
    model               text,
    cost_usd            numeric(10, 5),
    needs_recheck       boolean NOT NULL DEFAULT false,
    -- Alex
    alex_status         rule_status,                    -- only when she changes Reed's
    alex_notes          text NOT NULL DEFAULT '',
    reviewed_at         timestamptz,
    reviewed_by         text,
    UNIQUE (guide_id, key),
    UNIQUE (guide_id, ord),
    CHECK ((reed_status IS NULL) = (checked_at IS NULL)),
    CHECK ((reviewed_at IS NULL) = (reviewed_by IS NULL))
);
CREATE INDEX guide_rules_clauses ON guide_rules USING gin (clause_ids);
CREATE INDEX guide_rules_glossary ON guide_rules USING gin (glossary_ids);

-- ------------------------------------------------------------------------------------- integrity

-- Every id in clause_ids, glossary_ids and passage_ids names a row that exists (arrays cannot carry foreign keys).
CREATE FUNCTION check_refs() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE missing bigint;
BEGIN
    SELECT x INTO missing FROM unnest(NEW.clause_ids) x
     WHERE NOT EXISTS (SELECT 1 FROM policy_clauses c WHERE c.id = x) LIMIT 1;
    IF FOUND THEN
        RAISE EXCEPTION '%: clause % does not exist', TG_TABLE_NAME, missing;
    END IF;
    SELECT x INTO missing FROM unnest(NEW.glossary_ids) x
     WHERE NOT EXISTS (SELECT 1 FROM policy_glossary g WHERE g.id = x) LIMIT 1;
    IF FOUND THEN
        RAISE EXCEPTION '%: glossary entry % does not exist', TG_TABLE_NAME, missing;
    END IF;
    IF TG_TABLE_NAME = 'questionnaire_questions' THEN
        SELECT x INTO missing FROM unnest(NEW.passage_ids) x
         WHERE NOT EXISTS (SELECT 1 FROM document_passages p WHERE p.id = x) LIMIT 1;
        IF FOUND THEN
            RAISE EXCEPTION '%: passage % does not exist', TG_TABLE_NAME, missing;
        END IF;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER questionnaire_questions_refs BEFORE INSERT OR UPDATE OF clause_ids, glossary_ids, passage_ids
    ON questionnaire_questions FOR EACH ROW EXECUTE FUNCTION check_refs();
CREATE TRIGGER guide_rules_refs BEFORE INSERT OR UPDATE OF clause_ids, glossary_ids
    ON guide_rules FOR EACH ROW EXECUTE FUNCTION check_refs();

-- A policy version that stops being current (replaced or retired) flags every question and rule
-- that cites one of its clauses or definitions, so Alex sees which answers may be out of date.
CREATE FUNCTION flag_rechecks() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE ids bigint[]; gids bigint[];
BEGIN
    SELECT coalesce(array_agg(id), '{}') INTO ids FROM policy_clauses WHERE policy_id = OLD.id;
    SELECT coalesce(array_agg(id), '{}') INTO gids FROM policy_glossary WHERE policy_id = OLD.id;
    UPDATE questionnaire_questions SET needs_recheck = true
     WHERE NOT needs_recheck AND (clause_ids && ids OR glossary_ids && gids);
    UPDATE guide_rules SET needs_recheck = true
     WHERE NOT needs_recheck AND (clause_ids && ids OR glossary_ids && gids);
    RETURN NULL;
END $$;
CREATE TRIGGER policies_flag_rechecks AFTER UPDATE OF status ON policies
    FOR EACH ROW WHEN (OLD.status = 'current' AND NEW.status <> 'current') EXECUTE FUNCTION flag_rechecks();

-- ------------------------------------------------------------------------------------- journal

ALTER TABLE journal DROP CONSTRAINT journal_tab_check;
ALTER TABLE journal ADD CONSTRAINT journal_tab_check
    CHECK (tab IN ('guide', 'questionnaire', 'policies', 'documents'));
ALTER TABLE journal ADD FOREIGN KEY (document_id) REFERENCES documents;
ALTER TABLE journal ADD COLUMN questionnaire_id bigint REFERENCES questionnaires;
ALTER TABLE journal ADD COLUMN guide_id bigint REFERENCES guides;

-- Reed's answer or Alex's review of a question or rule changes: the row as it was goes to journal
-- first. Who made the change is the transaction's readily.by setting (SET LOCAL readily.by = 'alex'),
-- else the database user.
CREATE FUNCTION journal_answer() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE
    q boolean := TG_TABLE_NAME = 'questionnaire_questions';
    o jsonb := to_jsonb(OLD);
    n jsonb := to_jsonb(NEW);
    reed text[] := CASE WHEN q THEN ARRAY['reed_answer', 'reed_verdict', 'reed_explanation', 'policies_used',
                                          'clause_ids', 'glossary_ids', 'answered_at', 'model', 'cost_usd']
                        ELSE ARRAY['reed_status', 'reed_explanation', 'policies_used', 'clause_ids',
                                   'glossary_ids', 'checked_at', 'model', 'cost_usd'] END;
    alex text[] := CASE WHEN q THEN ARRAY['alex_answer', 'alex_notes', 'reviewed_at', 'reviewed_by']
                        ELSE ARRAY['alex_status', 'alex_notes', 'reviewed_at', 'reviewed_by'] END;
    k text;
    changed text[] := '{}';
    was jsonb := '{}';
BEGIN
    FOREACH k IN ARRAY reed || alex LOOP
        IF o -> k IS DISTINCT FROM n -> k THEN
            changed := changed || k;
        END IF;
        was := was || jsonb_build_object(k, o -> k);
    END LOOP;
    IF cardinality(changed) = 0 THEN
        RETURN NEW;
    END IF;
    INSERT INTO journal (by, tab, questionnaire_id, guide_id, item, action, detail)
    VALUES (coalesce(nullif(current_setting('readily.by', true), ''), session_user),
            CASE WHEN q THEN 'questionnaire' ELSE 'guide' END,
            CASE WHEN q THEN (o ->> 'questionnaire_id')::bigint END,
            CASE WHEN q THEN NULL ELSE (o ->> 'guide_id')::bigint END,
            CASE WHEN q THEN 'Q' || (o ->> 'n') ELSE o ->> 'key' END,
            CASE WHEN changed && reed THEN 'answer changed' ELSE 'review changed' END,
            jsonb_build_object('changed', to_jsonb(changed), 'was', was));
    RETURN NEW;
END $$;
CREATE TRIGGER questionnaire_questions_journal BEFORE UPDATE ON questionnaire_questions
    FOR EACH ROW EXECUTE FUNCTION journal_answer();
CREATE TRIGGER guide_rules_journal BEFORE UPDATE ON guide_rules
    FOR EACH ROW EXECUTE FUNCTION journal_answer();

-- ------------------------------------------------------------------------------------- access

DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA %I FROM %I', current_schema(), r);
            EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA %I FROM %I', current_schema(), r);
            EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA %I FROM %I', current_schema(), r);
        END IF;
    END LOOP;
END $$;
