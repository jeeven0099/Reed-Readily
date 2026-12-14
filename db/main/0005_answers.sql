-- The main database, part 5: everything Reed's answers and Alex's reviews hold, in columns.
--
-- 0002 kept only a summary of each answer (verdict, explanation, what was cited). The Questionnaire
-- and Guide-update tabs show and save more, and from here on all of it lives in the database:
--
--   questionnaire_questions / guide_rules   one row per question or rule: Reed's verdict and
--                                           explanation, the policies he looked in, rounds, words
--                                           read, cost; Alex's verdict, citations, note, how she decided
--   answer_parts                            each part of a question or rule: met, not met or conflict,
--                                           the clause that meets it, its quote and Reed's note
--   answer_reads                            every clause and definition Reed was shown for it, how it
--                                           was found, and the text exactly as he read it
--   questionnaires / guides                 what the tabs keep about the document itself
--   guide_parts, guide_part_sentences,      the parts of a guide rules are extracted from, their
--   guide_rulings                           sentences, and the sentences ruled out (heading, background)
--
-- The app names a change it makes (accept, change, undo) and adds what the journal tab shows with it
-- (the question, the verdicts, the note) through SET LOCAL readily.action / readily.detail, so each
-- decision is one journal entry holding both that and the row as it was. The import (db_import),
-- which fills the rows from the files and imports their journal, sets readily.quiet.
--
-- A part's citation moves to a policy's new version when the clause is unchanged, like the answer's
-- own citations (carry_citations), and Alex's citations count for a recheck too. When Reed's answer
-- changes, the journal keeps the parts it had, so an answer's history shows what each part said.

-- ------------------------------------------------------------------------------------- documents

ALTER TABLE questionnaires
    ADD COLUMN state        text NOT NULL DEFAULT 'ready' CHECK (state IN ('reading', 'ready')),
    ADD COLUMN has_form     boolean NOT NULL DEFAULT false,   -- the form can be filled in
    ADD COLUMN apl_code     text,                            -- APL 25-008: the APL its questions cite
    ADD COLUMN apl_note     text,                            -- a warning about the APL, shown on top
    ADD COLUMN form_note    text,                            -- a warning about the form, shown on top
    ADD COLUMN source_fmt   text NOT NULL DEFAULT '{n}',     -- how a question is named to Reed: ... Q{n}
    ADD COLUMN step_fmt     text NOT NULL DEFAULT '{n}';     -- its key in the saved Reed answers

ALTER TABLE questionnaire_questions
    ADD COLUMN apl_found        boolean,                    -- the APL text the question came from; NULL: not looked for
    ADD COLUMN apl_weak         boolean,                    -- matched on few words
    ADD COLUMN apl_by_heading   boolean,                    -- matched by its heading
    ADD COLUMN apl_heading      text,
    ADD COLUMN apl_pages        integer[] NOT NULL DEFAULT '{}',
    ADD COLUMN apl_text         text,
    ADD COLUMN apl_list         text[] NOT NULL DEFAULT '{}',   -- the list the passage introduces, item by item
    ADD COLUMN apl_match        double precision;           -- how well the question's words matched it (0-1)

ALTER TABLE guides
    ADD COLUMN state            text NOT NULL DEFAULT 'ready' CHECK (state IN ('parsing', 'ready', 'failed')),
    ADD COLUMN error            text,
    ADD COLUMN structure        jsonb,                          -- the parsed Guide: headings, paragraphs, tables
    ADD COLUMN sentences        integer,
    ADD COLUMN markers          jsonb NOT NULL DEFAULT '[]',    -- [{label: Updated January 2026, parts: 22}]
    ADD COLUMN selection        text[] NOT NULL DEFAULT '{}',   -- the parts currently chosen, by key
    ADD COLUMN chosen_mode      text CHECK (chosen_mode IN ('markers', 'full', 'sections')),
    ADD COLUMN chosen_sections  text[] NOT NULL DEFAULT '{}';

-- A part of a Guide that rules are extracted from. A key stays the same for the same sentences (sig).
CREATE TABLE guide_parts (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    guide_id        bigint NOT NULL REFERENCES guides,
    key             text NOT NULL,                  -- VIII.referrals (VIII.referrals~2 for a later wording)
    part_id         text NOT NULL,                  -- VIII.referrals
    title           text NOT NULL,
    pages           integer[] NOT NULL DEFAULT '{}',
    words           integer NOT NULL DEFAULT 0,
    marker          text,                           -- Updated January 2026
    sig             text NOT NULL,                  -- its sentences, hashed
    ruled           boolean NOT NULL DEFAULT false, -- rules were extracted from it (it has rulings)
    unresolved      jsonb NOT NULL DEFAULT '[]',    -- sentences the extraction could not account for
    UNIQUE (guide_id, key)
);

CREATE TABLE guide_part_sentences (
    part_id         bigint NOT NULL REFERENCES guide_parts ON DELETE CASCADE,
    ord             integer NOT NULL,
    sid             text NOT NULL,                  -- p99.s06, fn73
    kind            text,                           -- heading, paragraph, table_row, footnote ...
    heading         text NOT NULL DEFAULT '',
    page            integer,
    text            text NOT NULL,
    links           jsonb NOT NULL DEFAULT '[]',
    PRIMARY KEY (part_id, ord)
);

-- A sentence of a part that holds no rule, and why (heading, background ...).
CREATE TABLE guide_rulings (
    part_id         bigint NOT NULL REFERENCES guide_parts ON DELETE CASCADE,
    ord             integer NOT NULL,
    sid             text NOT NULL,
    ruling          text NOT NULL,
    reason          text NOT NULL DEFAULT '',
    PRIMARY KEY (part_id, ord)
);

ALTER TABLE guide_rules
    ADD COLUMN origin       text NOT NULL DEFAULT '',       -- "added by Alex" for a rule she wrote
    ADD COLUMN edited_at    timestamptz,                    -- when Alex last edited it
    ADD COLUMN checked_hash text,                           -- the rule as Reed checked it (stale if it differs)
    ADD COLUMN guide_source text;                           -- the Guide line Reed was given with it

-- ------------------------------------------------------------------------------------- Reed's answer

ALTER TABLE questionnaire_questions
    ADD COLUMN reed_claimed     verdict,                        -- Reed's own verdict, before his quotes were checked
    ADD COLUMN policies_read    text[] NOT NULL DEFAULT '{}',   -- the policies Reed looked in: GG.1503
    ADD COLUMN rounds           integer,                        -- search rounds Reed took
    ADD COLUMN words_read       integer,
    ADD COLUMN general_only     text[] NOT NULL DEFAULT '{}',   -- parts met only by a general clause
    ADD COLUMN problems         text[] NOT NULL DEFAULT '{}';   -- what was wrong with Reed's parts, if anything

ALTER TABLE guide_rules
    ADD COLUMN reed_claimed     rule_status,
    ADD COLUMN policies_read    text[] NOT NULL DEFAULT '{}',
    ADD COLUMN rounds           integer,
    ADD COLUMN words_read       integer,
    ADD COLUMN general_only     text[] NOT NULL DEFAULT '{}',
    ADD COLUMN problems         text[] NOT NULL DEFAULT '{}';

-- Each part of a question or rule, as Reed judged it.
CREATE TABLE answer_parts (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id     bigint REFERENCES questionnaire_questions ON DELETE CASCADE,
    rule_id         bigint REFERENCES guide_rules ON DELETE CASCADE,
    ord             integer NOT NULL,
    text            text NOT NULL,                  -- the part: "For out-of-Network hospice Providers ..."
    role            text,                           -- demand, condition ... (questionnaire parts)
    of_part         integer,                        -- the part it belongs to
    status          text NOT NULL CHECK (status IN ('met', 'not_met', 'conflict')),
    claimed_status  text CHECK (claimed_status IN ('met', 'not_met', 'conflict')),  -- Reed's, when his quote failed
    cited           text NOT NULL DEFAULT '',       -- the clause that meets it: EE.1141:II.E
    cited_part      text,                           -- the sub-item the quote is in: EE.1141:II.E.2
    cited_as        text,                           -- how Reed wrote it, when different
    policy          text,                           -- EE.1141
    title           text,                           -- the policy's title when Reed answered
    pages           integer[],                      -- where the quote is
    clause_ids      bigint[] NOT NULL DEFAULT '{}', -- that clause's rows (exact versions)
    glossary_ids    bigint[] NOT NULL DEFAULT '{}',
    quote           text NOT NULL DEFAULT '',
    quote_verified  boolean,                        -- the quote was found in the clause
    general         boolean NOT NULL DEFAULT false, -- met only by a general clause
    note            text NOT NULL DEFAULT '',       -- Reed's note on it
    extra           boolean NOT NULL DEFAULT false, -- a part Reed answered that the question does not have
    CHECK ((question_id IS NULL) <> (rule_id IS NULL)),
    UNIQUE (question_id, ord),
    UNIQUE (rule_id, ord)
);
CREATE INDEX answer_parts_clauses ON answer_parts USING gin (clause_ids);
CREATE INDEX answer_parts_glossary ON answer_parts USING gin (glossary_ids);
CREATE INDEX answer_parts_rule ON answer_parts (rule_id);

-- Every clause and definition Reed was shown for a question or rule, in order.
CREATE TABLE answer_reads (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id     bigint REFERENCES questionnaire_questions ON DELETE CASCADE,
    rule_id         bigint REFERENCES guide_rules ON DELETE CASCADE,
    kind            text NOT NULL CHECK (kind IN ('clause', 'definition')),
    ord             integer NOT NULL,
    ref             text NOT NULL,                  -- GG.1503:II.E, GG.1325:def:Provider
    found           text[] NOT NULL DEFAULT '{}',   -- the search hits it stands for
    how             text,                           -- neighbour, section reference, look_in ... (none: a search hit)
    via             text,                           -- the clause or policy that led to it
    source          text,                           -- definitions: own (the policy's) or glossary
    heading         text NOT NULL DEFAULT '',
    pages           integer[] NOT NULL DEFAULT '{}',
    text            text NOT NULL,                  -- exactly what Reed read
    clause_ids      bigint[] NOT NULL DEFAULT '{}', -- the rows read (exact versions; not moved on replace)
    glossary_ids    bigint[] NOT NULL DEFAULT '{}',
    CHECK ((question_id IS NULL) <> (rule_id IS NULL)),
    UNIQUE (question_id, kind, ord),
    UNIQUE (rule_id, kind, ord)
);
CREATE INDEX answer_reads_rule ON answer_reads (rule_id);

CREATE TRIGGER answer_parts_refs BEFORE INSERT OR UPDATE OF clause_ids, glossary_ids
    ON answer_parts FOR EACH ROW EXECUTE FUNCTION check_refs();
CREATE TRIGGER answer_reads_refs BEFORE INSERT OR UPDATE OF clause_ids, glossary_ids
    ON answer_reads FOR EACH ROW EXECUTE FUNCTION check_refs();

-- ------------------------------------------------------------------------------------- Alex's review

ALTER TABLE questionnaire_questions
    ADD COLUMN alex_action      text CHECK (alex_action IN ('accept', 'change')),
    ADD COLUMN alex_verdict     verdict,
    ADD COLUMN alex_cited       text[] NOT NULL DEFAULT '{}',   -- the clauses she ticked, in her order
    ADD COLUMN alex_clause_ids  bigint[] NOT NULL DEFAULT '{}',
    ADD COLUMN alex_glossary_ids bigint[] NOT NULL DEFAULT '{}',
    ADD COLUMN reed_verdict_seen verdict,                        -- Reed's verdict when she decided
    ADD CONSTRAINT alex_decided CHECK ((alex_action IS NULL) = (alex_verdict IS NULL)
                                       AND (alex_action IS NULL) = (reviewed_at IS NULL));
CREATE INDEX questionnaire_questions_alex_clauses ON questionnaire_questions USING gin (alex_clause_ids);

ALTER TABLE guide_rules
    ADD COLUMN alex_action      text CHECK (alex_action IN ('accept', 'change')),
    ADD COLUMN reed_status_seen rule_status,
    ADD CONSTRAINT alex_decided CHECK ((alex_action IS NULL) = (alex_status IS NULL)
                                       AND (alex_action IS NULL) = (reviewed_at IS NULL));

CREATE FUNCTION check_alex_refs() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE missing bigint;
BEGIN
    SELECT x INTO missing FROM unnest(NEW.alex_clause_ids) x
     WHERE NOT EXISTS (SELECT 1 FROM policy_clauses c WHERE c.id = x) LIMIT 1;
    IF FOUND THEN
        RAISE EXCEPTION '%: clause % does not exist', TG_TABLE_NAME, missing;
    END IF;
    SELECT x INTO missing FROM unnest(NEW.alex_glossary_ids) x
     WHERE NOT EXISTS (SELECT 1 FROM policy_glossary g WHERE g.id = x) LIMIT 1;
    IF FOUND THEN
        RAISE EXCEPTION '%: glossary entry % does not exist', TG_TABLE_NAME, missing;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER questionnaire_questions_alex_refs BEFORE INSERT OR UPDATE OF alex_clause_ids, alex_glossary_ids
    ON questionnaire_questions FOR EACH ROW EXECUTE FUNCTION check_alex_refs();

-- ------------------------------------------------------------------------------------- rechecks

-- As in 0004, with Alex's citations counted: a question is flagged when a clause she cited changed.
CREATE OR REPLACE FUNCTION recheck_plan(old_id bigint, piece_ids text[], context_texts text[], terms text[], definitions text[])
RETURNS TABLE (tab text, row_id bigint, moves integer, flag boolean)
LANGUAGE sql STABLE SET search_path FROM CURRENT AS $$
    WITH old_c AS (SELECT id FROM policy_clauses WHERE policy_id = old_id),
         old_g AS (SELECT id FROM policy_glossary WHERE policy_id = old_id),
         same AS (SELECT * FROM unchanged_rows(old_id, piece_ids, context_texts, terms, definitions)),
         citing AS (
             SELECT 'questionnaire' AS tab, id, clause_ids || alex_clause_ids AS clause_ids,
                    glossary_ids || alex_glossary_ids AS glossary_ids FROM questionnaire_questions
              WHERE (clause_ids || alex_clause_ids) && ARRAY(SELECT id FROM old_c)
                 OR (glossary_ids || alex_glossary_ids) && ARRAY(SELECT id FROM old_g)
             UNION ALL
             SELECT 'guide', id, clause_ids, glossary_ids FROM guide_rules
              WHERE clause_ids && ARRAY(SELECT id FROM old_c) OR glossary_ids && ARRAY(SELECT id FROM old_g))
    SELECT x.tab, x.id,
           (SELECT count(*)::integer FROM unnest(x.clause_ids) i JOIN same s ON s.kind = 'clause' AND s.old_row = i)
         + (SELECT count(*)::integer FROM unnest(x.glossary_ids) i JOIN same s ON s.kind = 'definition' AND s.old_row = i),
           EXISTS (SELECT 1 FROM unnest(x.clause_ids) i WHERE i IN (SELECT id FROM old_c)
                      AND NOT EXISTS (SELECT 1 FROM same s WHERE s.kind = 'clause' AND s.old_row = i))
        OR EXISTS (SELECT 1 FROM unnest(x.glossary_ids) i WHERE i IN (SELECT id FROM old_g)
                      AND NOT EXISTS (SELECT 1 FROM same s WHERE s.kind = 'definition' AND s.old_row = i))
      FROM citing x
$$;

-- As in 0004, and the parts' citations and Alex's move with the answer's own.
CREATE OR REPLACE FUNCTION carry_citations(old_id bigint, new_id bigint, flag_changed boolean) RETURNS void
LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE
    c_ids bigint[]; c_pieces text[]; c_texts text[];
    g_ids bigint[]; g_terms text[]; g_defs text[];
    c_from bigint[]; c_to bigint[]; g_from bigint[]; g_to bigint[];   -- old row -> new row, unchanged ones
BEGIN
    SELECT coalesce(array_agg(id ORDER BY ord), '{}'), coalesce(array_agg(piece_id ORDER BY ord), '{}'),
           coalesce(array_agg(context_text ORDER BY ord), '{}')
      INTO c_ids, c_pieces, c_texts FROM policy_clauses WHERE policy_id = new_id;
    SELECT coalesce(array_agg(id ORDER BY ord), '{}'), coalesce(array_agg(term ORDER BY ord), '{}'),
           coalesce(array_agg(definition ORDER BY ord), '{}')
      INTO g_ids, g_terms, g_defs FROM policy_glossary WHERE policy_id = new_id;
    SELECT array_agg(u.old_row) FILTER (WHERE u.kind = 'clause'), array_agg(c_ids[u.pos]) FILTER (WHERE u.kind = 'clause'),
           array_agg(u.old_row) FILTER (WHERE u.kind = 'definition'), array_agg(g_ids[u.pos]) FILTER (WHERE u.kind = 'definition')
      INTO c_from, c_to, g_from, g_to
      FROM unchanged_rows(old_id, c_pieces, c_texts, g_terms, g_defs) u;
    PERFORM set_config('readily.moving', (SELECT code FROM policies WHERE id = old_id), true);
    UPDATE questionnaire_questions q
       SET clause_ids = ARRAY(SELECT coalesce(c_to[array_position(c_from, t.i)], t.i)
                                FROM unnest(q.clause_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
           glossary_ids = ARRAY(SELECT coalesce(g_to[array_position(g_from, t.i)], t.i)
                                  FROM unnest(q.glossary_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
           alex_clause_ids = ARRAY(SELECT coalesce(c_to[array_position(c_from, t.i)], t.i)
                                     FROM unnest(q.alex_clause_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
           alex_glossary_ids = ARRAY(SELECT coalesce(g_to[array_position(g_from, t.i)], t.i)
                                       FROM unnest(q.alex_glossary_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
           needs_recheck = q.needs_recheck OR (flag_changed AND p.flag)
      FROM recheck_plan(old_id, c_pieces, c_texts, g_terms, g_defs) p
     WHERE p.tab = 'questionnaire' AND p.row_id = q.id;
    UPDATE guide_rules r
       SET clause_ids = ARRAY(SELECT coalesce(c_to[array_position(c_from, t.i)], t.i)
                                FROM unnest(r.clause_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
           glossary_ids = ARRAY(SELECT coalesce(g_to[array_position(g_from, t.i)], t.i)
                                  FROM unnest(r.glossary_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
           needs_recheck = r.needs_recheck OR (flag_changed AND p.flag)
      FROM recheck_plan(old_id, c_pieces, c_texts, g_terms, g_defs) p
     WHERE p.tab = 'guide' AND p.row_id = r.id;
    IF c_from IS NOT NULL OR g_from IS NOT NULL THEN
        UPDATE answer_parts a
           SET clause_ids = ARRAY(SELECT coalesce(c_to[array_position(c_from, t.i)], t.i)
                                    FROM unnest(a.clause_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k),
               glossary_ids = ARRAY(SELECT coalesce(g_to[array_position(g_from, t.i)], t.i)
                                      FROM unnest(a.glossary_ids) WITH ORDINALITY AS t(i, k) ORDER BY t.k)
         WHERE a.clause_ids && coalesce(c_from, '{}') OR a.glossary_ids && coalesce(g_from, '{}');
    END IF;
    PERFORM set_config('readily.moving', '', true);
END $$;

-- ------------------------------------------------------------------------------------- journal

-- As in 0004, with the new columns; when Reed's answer changes, the parts it had are kept too.
CREATE OR REPLACE FUNCTION journal_answer() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
DECLARE
    q boolean := TG_TABLE_NAME = 'questionnaire_questions';
    o jsonb := to_jsonb(OLD);
    n jsonb := to_jsonb(NEW);
    reed text[] := CASE WHEN q THEN ARRAY['reed_answer', 'reed_verdict', 'reed_claimed', 'reed_explanation', 'policies_used',
                                          'clause_ids', 'glossary_ids', 'answered_at', 'model', 'cost_usd',
                                          'policies_read', 'rounds', 'words_read', 'general_only', 'problems']
                        ELSE ARRAY['reed_status', 'reed_claimed', 'reed_explanation', 'policies_used', 'clause_ids',
                                   'glossary_ids', 'checked_at', 'model', 'cost_usd', 'policies_read', 'rounds',
                                   'words_read', 'general_only', 'problems', 'checked_hash', 'guide_source'] END;
    alex text[] := CASE WHEN q THEN ARRAY['alex_answer', 'alex_notes', 'reviewed_at', 'reviewed_by', 'alex_action',
                                          'alex_verdict', 'alex_cited', 'alex_clause_ids', 'alex_glossary_ids',
                                          'reed_verdict_seen']
                        ELSE ARRAY['alex_status', 'alex_notes', 'reviewed_at', 'reviewed_by', 'alex_action',
                                   'reed_status_seen'] END;
    moving text := coalesce(current_setting('readily.moving', true), '');
    act text := nullif(current_setting('readily.action', true), '');   -- the app's name for the change
    extra text := nullif(current_setting('readily.detail', true), ''); -- and what it adds (JSON)
    k text;
    changed text[] := '{}';
    was jsonb := '{}';
    detail jsonb;
BEGIN
    IF current_setting('readily.quiet', true) = 'on' THEN   -- the import: the files' history is the journal it imports
        RETURN NEW;
    END IF;
    FOREACH k IN ARRAY reed || alex LOOP
        IF o -> k IS DISTINCT FROM n -> k THEN
            changed := changed || k;
        END IF;
        was := was || jsonb_build_object(k, o -> k);
    END LOOP;
    IF cardinality(changed) = 0 THEN
        RETURN NEW;
    END IF;
    detail := jsonb_build_object('changed', to_jsonb(changed), 'was', was);
    IF moving <> '' AND changed <@ ARRAY['clause_ids', 'glossary_ids', 'alex_clause_ids', 'alex_glossary_ids'] THEN
        detail := detail || jsonb_build_object('policy', moving);
    ELSIF changed && reed THEN
        detail := jsonb_set(detail, '{was,parts}', coalesce((
            SELECT jsonb_agg(jsonb_build_object('text', a.text, 'status', a.status, 'cited', a.cited,
                                                'quote', a.quote, 'note', a.note) ORDER BY a.ord)
              FROM answer_parts a
             WHERE CASE WHEN q THEN a.question_id ELSE a.rule_id END = OLD.id), '[]'));
    END IF;
    IF extra IS NOT NULL AND NOT detail ? 'policy' THEN
        detail := extra::jsonb || detail;
    END IF;
    INSERT INTO journal (by, tab, questionnaire_id, guide_id, item, action, detail)
    VALUES (coalesce(nullif(current_setting('readily.by', true), ''), session_user),
            CASE WHEN q THEN 'questionnaire' ELSE 'guide' END,
            CASE WHEN q THEN (o ->> 'questionnaire_id')::bigint END,
            CASE WHEN q THEN NULL ELSE (o ->> 'guide_id')::bigint END,
            CASE WHEN q THEN 'Q' || (o ->> 'n') ELSE o ->> 'key' END,
            CASE WHEN detail ? 'policy' THEN 'citations moved'
                 WHEN act IS NOT NULL THEN act
                 WHEN changed && reed THEN 'answer changed' ELSE 'review changed' END,
            detail);
    RETURN NEW;
END $$;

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
