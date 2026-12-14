-- The main database, part 4: which answers a new policy version really puts in doubt.
--
-- Until now, any policy version that stopped being current flagged every question and rule citing
-- it, even when the new version's wording was the same (a re-upload, a typo fixed elsewhere in the
-- policy). Alex's recheck list then fills with answers nothing has changed for. From here on:
--
--   a clause or definition that is unchanged in the new version   the citation moves to the new
--                                                                  version's row; not flagged
--   a clause or definition that changed or is gone                 the citation stays on the old row
--                                                                  (what Reed read); flagged
--   the policy retired                                             every citation stays; flagged
--
-- Unchanged means: a clause with the same piece id (GG.1503:II.D) whose text with its headings
-- (context_text, what Reed is shown) is the same apart from whitespace; a definition with the same
-- term (case aside) and the same definition apart from whitespace.
--
-- The check runs when the transaction that replaces the policy commits (a deferred trigger), since
-- the old version is marked superseded before the new one is inserted. A moved citation is journaled
-- as "citations moved", naming the policy; a flag is not journaled (it is not an answer change).
--
-- Finally, replacements made before this migration are put right: citations to unchanged clauses
-- move to the current version, and a flag is cleared where every citation is then current.

CREATE FUNCTION norm_ws(t text) RETURNS text LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
    RETURN btrim(regexp_replace(t, '\s+', ' ', 'g'));

-- The clause and glossary rows of policy row old_id that are unchanged in a new version, given as
-- arrays in its order (clauses: piece ids and context texts; definitions: terms and definitions).
-- pos is the position (1-based) of the matching item in the new version's arrays. Used both by the
-- trigger (the new version's rows) and by an upload's preview (the PDF read, not yet stored), so the
-- preview counts exactly what the commit will do.
CREATE FUNCTION unchanged_rows(old_id bigint, piece_ids text[], context_texts text[], terms text[], definitions text[])
RETURNS TABLE (kind text, old_row bigint, pos integer) LANGUAGE sql STABLE SET search_path FROM CURRENT AS $$
    SELECT 'clause', c.id, n.pos::integer
      FROM policy_clauses c
      JOIN unnest(piece_ids, context_texts) WITH ORDINALITY AS n(piece_id, context_text, pos)
        ON n.piece_id = c.piece_id AND norm_ws(n.context_text) = norm_ws(c.context_text)
     WHERE c.policy_id = old_id
    UNION ALL
    (SELECT DISTINCT ON (g.id) 'definition', g.id, n.pos::integer
       FROM policy_glossary g
       JOIN unnest(terms, definitions) WITH ORDINALITY AS n(term, definition, pos)
         ON lower(n.term) = lower(g.term) AND norm_ws(n.definition) = norm_ws(g.definition)
      WHERE g.policy_id = old_id
      ORDER BY g.id, n.pos)
$$;

-- Every question and rule citing policy row old_id, and whether it must be rechecked against the
-- new version described by the arrays (empty arrays: the policy is retired).
CREATE FUNCTION recheck_plan(old_id bigint, piece_ids text[], context_texts text[], terms text[], definitions text[])
RETURNS TABLE (tab text, row_id bigint, moves integer, flag boolean)
LANGUAGE sql STABLE SET search_path FROM CURRENT AS $$
    WITH old_c AS (SELECT id FROM policy_clauses WHERE policy_id = old_id),
         old_g AS (SELECT id FROM policy_glossary WHERE policy_id = old_id),
         same AS (SELECT * FROM unchanged_rows(old_id, piece_ids, context_texts, terms, definitions)),
         citing AS (
             SELECT 'questionnaire' AS tab, id, clause_ids, glossary_ids FROM questionnaire_questions
              WHERE clause_ids && ARRAY(SELECT id FROM old_c) OR glossary_ids && ARRAY(SELECT id FROM old_g)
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

-- Move the citations of old_id's unchanged rows to policy row new_id (NULL: retired, nothing moves),
-- and flag (when flag_changed) the answers citing a row that changed or is gone.
CREATE FUNCTION carry_citations(old_id bigint, new_id bigint, flag_changed boolean) RETURNS void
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
    PERFORM set_config('readily.moving', '', true);
END $$;

-- A policy version stops being current: at commit, carry its citations to the version that replaced
-- it (if any) and flag what changed.
DROP TRIGGER policies_flag_rechecks ON policies;
DROP FUNCTION flag_rechecks();
CREATE FUNCTION flag_rechecks() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
BEGIN
    PERFORM carry_citations(OLD.id, (SELECT id FROM policies WHERE code = OLD.code AND status = 'current'), true);
    RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER policies_flag_rechecks AFTER UPDATE OF status ON policies
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW WHEN (OLD.status = 'current' AND NEW.status <> 'current') EXECUTE FUNCTION flag_rechecks();

-- The journal names a moved citation as such, not as a new answer from Reed.
CREATE OR REPLACE FUNCTION journal_answer() RETURNS trigger LANGUAGE plpgsql SET search_path FROM CURRENT AS $$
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
    moving text := coalesce(current_setting('readily.moving', true), '');
    k text;
    changed text[] := '{}';
    was jsonb := '{}';
    detail jsonb;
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
    detail := jsonb_build_object('changed', to_jsonb(changed), 'was', was);
    IF moving <> '' AND changed <@ ARRAY['clause_ids', 'glossary_ids'] THEN
        detail := detail || jsonb_build_object('policy', moving);
    END IF;
    INSERT INTO journal (by, tab, questionnaire_id, guide_id, item, action, detail)
    VALUES (coalesce(nullif(current_setting('readily.by', true), ''), session_user),
            CASE WHEN q THEN 'questionnaire' ELSE 'guide' END,
            CASE WHEN q THEN (o ->> 'questionnaire_id')::bigint END,
            CASE WHEN q THEN NULL ELSE (o ->> 'guide_id')::bigint END,
            CASE WHEN q THEN 'Q' || (o ->> 'n') ELSE o ->> 'key' END,
            CASE WHEN detail ? 'policy' THEN 'citations moved'
                 WHEN changed && reed THEN 'answer changed' ELSE 'review changed' END,
            detail);
    RETURN NEW;
END $$;

-- ------------------------------------------------------------------------------------- past replacements

DO $$
DECLARE r record;
BEGIN
    IF nullif(current_setting('readily.by', true), '') IS NULL THEN
        PERFORM set_config('readily.by', 'migration 0004', true);
    END IF;
    FOR r IN SELECT o.id AS old_id, c.id AS new_id
               FROM policies o JOIN policies c ON c.code = o.code AND c.status = 'current'
              WHERE o.status = 'superseded' ORDER BY o.code, o.version LOOP
        PERFORM carry_citations(r.old_id, r.new_id, false);
    END LOOP;
    UPDATE questionnaire_questions x SET needs_recheck = false
     WHERE needs_recheck AND NOT EXISTS (
           SELECT 1 FROM policy_clauses c JOIN policies p ON p.id = c.policy_id
            WHERE c.id = ANY(x.clause_ids) AND p.status <> 'current')
       AND NOT EXISTS (
           SELECT 1 FROM policy_glossary g JOIN policies p ON p.id = g.policy_id
            WHERE g.id = ANY(x.glossary_ids) AND p.status <> 'current');
    UPDATE guide_rules x SET needs_recheck = false
     WHERE needs_recheck AND NOT EXISTS (
           SELECT 1 FROM policy_clauses c JOIN policies p ON p.id = c.policy_id
            WHERE c.id = ANY(x.clause_ids) AND p.status <> 'current')
       AND NOT EXISTS (
           SELECT 1 FROM policy_glossary g JOIN policies p ON p.id = g.policy_id
            WHERE g.id = ANY(x.glossary_ids) AND p.status <> 'current');
END $$;

-- ------------------------------------------------------------------------------------- access

DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA %I FROM %I', current_schema(), r);
        END IF;
    END LOOP;
END $$;
