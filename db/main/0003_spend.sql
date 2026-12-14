-- The main database, part 3: what the model calls on the company key cost, and their saved answers.
--
-- Applied by readily/db.py after 0002, in the same schema. Every paid call is one llm_calls row
-- (append-only, so the spend record cannot be rewritten); the answer it returned is kept in
-- llm_responses, so replaying a step gives back exactly that answer without paying again. Each
-- question's and rule's own cost stays on its row (cost_usd); this is the full record behind it.

CREATE TABLE llm_responses (
    step        text NOT NULL,                  -- questionnaire.Q12, guide.VIII.referrals.A3
    cache_key   text NOT NULL,                  -- hash of the full request
        -- keyed by step and request together: the same request made for two steps keeps both
        -- answers, so replaying a step gives back exactly what that step was answered with
    model       text NOT NULL,
    response    jsonb NOT NULL,                 -- parsed output, usage, cost
    created_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (step, cache_key)
);

CREATE TABLE llm_calls (
    id                          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    at                          timestamptz NOT NULL DEFAULT now(),
    step                        text NOT NULL,
    model                       text NOT NULL,
    effort                      text,
    input_tokens                integer NOT NULL CHECK (input_tokens >= 0),
    output_tokens               integer NOT NULL CHECK (output_tokens >= 0),
    cache_creation_input_tokens integer NOT NULL DEFAULT 0 CHECK (cache_creation_input_tokens >= 0),
    cache_read_input_tokens     integer NOT NULL DEFAULT 0 CHECK (cache_read_input_tokens >= 0),
    cost_usd                    numeric(10, 5) NOT NULL CHECK (cost_usd >= 0),
    cache_key                   text,           -- the saved answer (calls logged before answers were keyed have none)
    FOREIGN KEY (step, cache_key) REFERENCES llm_responses (step, cache_key)
);
CREATE INDEX llm_calls_at ON llm_calls (at);
CREATE INDEX llm_calls_step ON llm_calls (step);
CREATE TRIGGER llm_calls_append_only BEFORE UPDATE OR DELETE ON llm_calls
    FOR EACH ROW EXECUTE FUNCTION refuse_change();

DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['anon', 'authenticated'] LOOP
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('REVOKE ALL ON llm_responses, llm_calls FROM %I', r);
            EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA %I FROM %I', current_schema(), r);
        END IF;
    END LOOP;
END $$;
