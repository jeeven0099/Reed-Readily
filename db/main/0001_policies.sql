-- The main database, part 1: the policy library (docs/ARCHITECTURE.md section 13, docs/design.md section 5).
--
-- Applied by readily/db.py, which creates the schema, sets search_path to it, and runs each file in
-- one transaction. Names here are unqualified on purpose, so the same files can build a scratch schema
-- for the tests. Uses only core Postgres (14 or later): no extensions.
--
-- What it holds:
--   policies              one row per version of each P&P: its header, outline and split; at most
--                         one current row per policy code
--   policy_clauses        each policy row's clauses and tables (the evidence)
--   policy_glossary       every definition of every policy row, in one table, with its pages
--   embeddings            every embedded text, its vector and its model, so search can be rebuilt
--                         without embedding again
--   journal               every decision, rule edit and library change, for the Profile tab
--   outbox                changes still to be applied to the search database
--
-- journal only ever grows: updates and deletes are refused. Guides, questionnaires, verdicts and
-- spend are in 0002.

-- ------------------------------------------------------------------------------------- shared

-- SHA-256 of a text's UTF-8 bytes, in hex: the key of an embedded text. Immutable because the
-- database encoding is UTF-8 (checked here), which convert_to alone cannot promise.
DO $$ BEGIN
    IF current_setting('server_encoding') <> 'UTF8' THEN
        RAISE EXCEPTION 'the database must use UTF8, not %', current_setting('server_encoding');
    END IF;
END $$;
CREATE FUNCTION text_sha(t text) RETURNS text LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
    RETURN encode(sha256(convert_to(t, 'UTF8')), 'hex');

CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only: % refused', TG_TABLE_NAME, TG_OP;
END $$;

-- ------------------------------------------------------------------------------------- policies

CREATE TABLE embeddings (
    model       text NOT NULL,                  -- BAAI/bge-large-en-v1.5
    text_sha    text GENERATED ALWAYS AS (text_sha(text)) STORED,
    text        text NOT NULL,                  -- exactly what was embedded
    vec         real[] NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (model, text_sha),
    CHECK (array_ndims(vec) = 1 AND cardinality(vec) > 0)
);

-- One row per version of a policy: uploading a new revision of GG.1503 adds a row and marks the
-- one before it superseded; retiring it marks its current row retired. Old rows stay, with their
-- clauses and definitions, so an old verdict still names the exact wording it was shown.
CREATE TABLE policies (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code                text NOT NULL CHECK (code ~ '^[A-Z]{2,3}\.\d{4}[a-z]?$'),   -- GG.1503
    version             integer NOT NULL CHECK (version > 0),  -- 1, 2, 3 ... per code
    status              text NOT NULL CHECK (status IN ('current', 'superseded', 'retired')),
    folder              text NOT NULL,          -- GG: where its PDF is filed
    title               text NOT NULL,
    department          text,                   -- Medical Management
    section             text,                   -- Long Term Services and Supports
    effective           date,
    revised             date,
    ceo_approval        date,
    lines_of_business   text[] NOT NULL DEFAULT '{}',   -- Medi-Cal, OneCare
    applies_found       boolean NOT NULL,       -- the "Applicable to" boxes were read
    in_scope            boolean NOT NULL,       -- applies to Medi-Cal: searched and checked
    pages               integer NOT NULL CHECK (pages > 0),
    file_name           text NOT NULL,          -- GG.1503_CEO20240924_v20240901.pdf
    file_sha256         text CHECK (file_sha256 ~ '^[0-9a-f]{64}$'),   -- the PDF uploaded
    purpose             text NOT NULL DEFAULT '',
    sections            jsonb NOT NULL DEFAULT '[]',    -- the headings found, in order
    outline             jsonb NOT NULL DEFAULT '[]',    -- the numbered items, for the reader
    attachments         jsonb NOT NULL DEFAULT '[]',
    "references"        jsonb NOT NULL DEFAULT '[]',
    revision_history    jsonb NOT NULL DEFAULT '[]',
    policies_cited      text[] NOT NULL DEFAULT '{}',
    apls_cited          text[] NOT NULL DEFAULT '{}',
    tables              jsonb NOT NULL DEFAULT '[]',    -- tables read whole, with their rows
    split_report        jsonb NOT NULL DEFAULT '{}',    -- what the splitter rejected or warned about
    summary_sha         text,                   -- the summary text used to pick policies, in embeddings
    extra               jsonb NOT NULL DEFAULT '{}',    -- anything else the splitter wrote
    added_at            timestamptz NOT NULL DEFAULT now(),
    added_by            text NOT NULL,
    UNIQUE (code, version)
);
CREATE UNIQUE INDEX policies_one_current ON policies (code) WHERE status = 'current';

CREATE TABLE policy_clauses (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    policy_id       bigint NOT NULL REFERENCES policies,   -- the exact policy row (version)
    piece_id        text NOT NULL,              -- GG.1503:II.D: the same in every version
    ord             integer NOT NULL,           -- order in the policy, for neighbours
    label           text NOT NULL,              -- II.D
    section         text NOT NULL,              -- POLICY, PROCEDURE
    kind            text NOT NULL CHECK (kind IN ('clause', 'table')),
    text            text NOT NULL,
    context_text    text NOT NULL,              -- the text with its headings: what is embedded
    page_start      integer NOT NULL CHECK (page_start > 0),
    page_end        integer NOT NULL,
    page_map        jsonb NOT NULL DEFAULT '[]',
    words           integer NOT NULL CHECK (words >= 0),
    policies_cited  text[] NOT NULL DEFAULT '{}',
    apls_cited      text[] NOT NULL DEFAULT '{}',
    embed_sha       text NOT NULL,              -- context_text's key in embeddings
    extra           jsonb NOT NULL DEFAULT '{}',
    UNIQUE (policy_id, piece_id),
    UNIQUE (policy_id, ord),
    CHECK (page_end >= page_start)
);
CREATE INDEX policy_clauses_piece ON policy_clauses (piece_id);

-- Every glossary entry of every policy row. The glossary Reed reads (one entry per distinct
-- wording, listing the policies that use it) is built from the current rows' entries when the
-- library is loaded, so it cannot drift from them.
CREATE TABLE policy_glossary (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    policy_id   bigint NOT NULL REFERENCES policies,   -- the exact policy row (version)
    ord         integer NOT NULL,               -- order in that policy's glossary
    term        text NOT NULL,                  -- Terminally Ill
    definition  text NOT NULL,
    page_start  integer NOT NULL CHECK (page_start > 0),
    page_end    integer NOT NULL,
    apls_cited  text[] NOT NULL DEFAULT '{}',
    embed_sha   text GENERATED ALWAYS AS (text_sha(term || ': ' || definition)) STORED,
        -- the definition's search text ("term: definition") in embeddings
    UNIQUE (policy_id, ord),
    CHECK (page_end >= page_start)
);
CREATE INDEX policy_glossary_policy ON policy_glossary (policy_id);

-- ------------------------------------------------------------------------------------- journal

CREATE TABLE journal (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    at          timestamptz NOT NULL DEFAULT now(),
    by          text NOT NULL,
    tab         text NOT NULL CHECK (tab IN ('guide', 'questionnaire', 'policies')),
    document_id bigint,                         -- the guide or questionnaire (foreign key: 0002)
    policy_id   bigint REFERENCES policies,     -- the policy row added or retired
    item        text,                           -- rule id, question number, policy code
    action      text NOT NULL,                  -- accept, change, undo, edit rule, add, retire, ...
    detail      jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX journal_at ON journal (at);
CREATE TRIGGER journal_append_only BEFORE UPDATE OR DELETE ON journal
    FOR EACH ROW EXECUTE FUNCTION refuse_change();

-- ------------------------------------------------------------------------------------- search sync

CREATE TABLE outbox (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at  timestamptz NOT NULL DEFAULT now(),
    topic       text NOT NULL CHECK (topic IN ('index_version', 'unindex_version', 'definitions', 'rebuild')),
    payload     jsonb NOT NULL DEFAULT '{}',
    attempts    integer NOT NULL DEFAULT 0,
    last_error  text,
    done_at     timestamptz
);
CREATE INDEX outbox_pending ON outbox (id) WHERE done_at IS NULL;

-- ------------------------------------------------------------------------------------- access

-- Only the app's own role reads this schema. On Supabase the roles behind its public API (anon,
-- authenticated) get nothing here, even if the schema is later exposed to that API by mistake.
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
