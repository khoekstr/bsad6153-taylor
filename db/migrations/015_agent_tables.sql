-- Apply once on an existing database, then run db/roles.sql.
BEGIN;
CREATE TABLE public.agent_runs (
 run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 finished_at timestamptz CHECK (finished_at >= started_at),
 status text NOT NULL DEFAULT 'running'
   CHECK (status IN ('running', 'completed', 'skipped', 'deferred', 'failed')),
 goal text NOT NULL CHECK (length(btrim(goal)) > 0),
 steps jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(steps) = 'array'),
 tokens_in bigint NOT NULL DEFAULT 0 CHECK (tokens_in >= 0),
 tokens_out bigint NOT NULL DEFAULT 0 CHECK (tokens_out >= 0),
 cost_usd numeric(14,8) NOT NULL DEFAULT 0 CHECK (cost_usd >= 0)
);

CREATE TABLE public.agent_proposals (
 proposal_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 run_id bigint NOT NULL REFERENCES public.agent_runs(run_id),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 content jsonb NOT NULL CHECK (jsonb_typeof(content) = 'object'),
 evidence jsonb NOT NULL CHECK (jsonb_typeof(evidence) = 'object'),
 status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected')),
 reviewed_at timestamptz,
 reviewer_note text
);
ALTER TABLE public.agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_proposals ENABLE ROW LEVEL SECURITY;
COMMIT;
