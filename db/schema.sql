-- Empty database installation through migration 019 (December 7, 2026).
-- Existing installations use the numbered migrations appropriate to their starting point.
BEGIN;
SET LOCAL search_path = public, pg_catalog;
CREATE SCHEMA library_display;
REVOKE ALL ON SCHEMA library_display FROM PUBLIC;

CREATE TABLE public.works (
    work_id bigint GENERATED ALWAYS AS IDENTITY,
    source text NOT NULL,
    title text NOT NULL,
    openalex_id text,
    doi text,
    work_type text,
    publication_date date,
    publication_year integer,
    language text,
    abstract text,
    openalex_topic text,
    source_url text,
    pdf_url text,
    file_path text,
    is_open_access boolean,
    raw jsonb,
    first_seen_at timestamptz DEFAULT now() NOT NULL,
    last_updated_at timestamptz DEFAULT now() NOT NULL,
    cited_by_count bigint GENERATED ALWAYS AS (
      CASE WHEN source = 'openalex' AND jsonb_typeof(raw->'cited_by_count') = 'number'
        AND raw->>'cited_by_count' ~ '^[0-9]{1,18}$'
        THEN (raw->>'cited_by_count')::bigint END) STORED,
    publication_name text GENERATED ALWAYS AS (
      CASE WHEN source = 'openalex' THEN nullif(btrim(raw#>>'{primary_location,source,display_name}'),'') END) STORED,
    is_retracted boolean GENERATED ALWAYS AS (
      CASE WHEN source = 'openalex' AND jsonb_typeof(raw->'is_retracted') = 'boolean'
        THEN (raw->>'is_retracted')::boolean END) STORED,
    metadata_checked_at timestamptz,
    ai_scope text,
    CONSTRAINT works_ai_scope_check CHECK (ai_scope IN ('in_scope', 'excluded', 'unverified')),
    CONSTRAINT works_check CHECK ((source <> 'openalex') OR (openalex_id IS NOT NULL)),
    CONSTRAINT works_check1 CHECK ((source <> 'upload') OR ((file_path IS NOT NULL) AND (length(btrim(file_path)) > 0))),
    CONSTRAINT works_openalex_id_check CHECK (openalex_id ~ '^https://openalex.org/W[0-9]+$'),
    CONSTRAINT works_openalex_id_key UNIQUE (openalex_id),
    CONSTRAINT works_pkey PRIMARY KEY (work_id),
    CONSTRAINT works_publication_year_check CHECK ((publication_year >= 1) AND (publication_year <= 9999)),
    CONSTRAINT works_source_check CHECK (source IN ('openalex', 'upload')),
    CONSTRAINT works_title_check CHECK (length(btrim(title)) > 0)
);
ALTER TABLE public.works ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.authorships (
    authorship_id bigint GENERATED ALWAYS AS IDENTITY,
    work_id bigint NOT NULL,
    author_name text NOT NULL,
    author_openalex_id text,
    author_order integer,
    first_seen_at timestamptz DEFAULT now() NOT NULL,
    last_updated_at timestamptz DEFAULT now() NOT NULL,
    CONSTRAINT authorships_author_name_check CHECK (length(btrim(author_name)) > 0),
    CONSTRAINT authorships_author_openalex_id_check CHECK (author_openalex_id ~ '^https://openalex.org/A[0-9]+$'),
    CONSTRAINT authorships_author_order_check CHECK (author_order > 0),
    CONSTRAINT authorships_pkey PRIMARY KEY (authorship_id),
    CONSTRAINT authorships_work_id_author_openalex_id_key UNIQUE (work_id, author_openalex_id),
    CONSTRAINT authorships_work_id_author_order_key UNIQUE (work_id, author_order),
    CONSTRAINT authorships_work_id_fkey FOREIGN KEY (work_id) REFERENCES works(work_id)
);
ALTER TABLE public.authorships ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.reading_notes (
    note_id bigint GENERATED ALWAYS AS IDENTITY,
    work_id bigint,
    reading_status text,
    notes text,
    key_references text,
    stopped_reason text,
    read_at timestamptz,
    first_seen_at timestamptz DEFAULT now() NOT NULL,
    last_updated_at timestamptz DEFAULT now() NOT NULL,
    import_key text,
    quoted_passage text,
    deleted_at timestamptz,
    assessed_at timestamptz,
    value_rating integer,
    value_reason text,
    is_favorite boolean,
    starred_at timestamptz,
    come_back_to_it boolean,
    CONSTRAINT reading_notes_pkey PRIMARY KEY (note_id),
    CONSTRAINT reading_notes_reading_status_check CHECK (reading_status IN ('not_started', 'abstract_only', 'partial', 'complete')),
    CONSTRAINT reading_notes_value_rating_check CHECK ((value_rating >= 1) AND (value_rating <= 5)),
    CONSTRAINT reading_notes_work_id_fkey FOREIGN KEY (work_id) REFERENCES works(work_id)
);
CREATE INDEX reading_notes_latest_assessment ON public.reading_notes USING btree (work_id, assessed_at DESC, note_id DESC) WHERE ((assessed_at IS NOT NULL) AND (deleted_at IS NULL));
CREATE INDEX reading_notes_work_idx ON public.reading_notes USING btree (work_id);
CREATE UNIQUE INDEX reading_notes_import_key_key ON public.reading_notes USING btree (import_key);
ALTER TABLE public.reading_notes ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.note_history (
    revision_id bigint GENERATED ALWAYS AS IDENTITY,
    note_id bigint NOT NULL,
    snapshot jsonb NOT NULL,
    changed_at timestamptz DEFAULT now() NOT NULL,
    CONSTRAINT note_history_note_id_fkey FOREIGN KEY (note_id) REFERENCES reading_notes(note_id),
    CONSTRAINT note_history_pkey PRIMARY KEY (revision_id)
);
ALTER TABLE public.note_history ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.work_assessments (
    assessment_id bigint GENERATED ALWAYS AS IDENTITY,
    import_key text,
    work_id bigint NOT NULL,
    assessed_by text NOT NULL,
    categories text[],
    value_rating integer,
    value_reason text,
    summary text,
    relevance_reason text,
    estimated_reading_minutes integer,
    review_basis text,
    assessment_reason text,
    model_used text,
    first_seen_at timestamptz DEFAULT now() NOT NULL,
    last_updated_at timestamptz DEFAULT now() NOT NULL,
    estimated_reading_basis text,
    -- The original attribution check and the later AI-only rule both exist in Supabase.
    CONSTRAINT work_assessments_assessed_by_check CHECK (assessed_by IN ('user', 'ai')),
    CONSTRAINT work_assessments_assessed_by_check1 CHECK (assessed_by = 'ai'),
    CONSTRAINT work_assessments_assessment_reason_check CHECK (length(btrim(assessment_reason)) > 0),
    CONSTRAINT work_assessments_categories_check CHECK ((categories <@ ARRAY['Learning', 'Work', 'Information', 'Society', 'Technology', 'Discovery']) AND (array_position(categories, NULL::text) IS NULL)),
    CONSTRAINT work_assessments_check CHECK ((assessed_by <> 'ai') OR ((review_basis IS NOT NULL) AND (assessment_reason IS NOT NULL) AND (model_used IS NOT NULL))),
    CONSTRAINT work_assessments_check2 CHECK ((assessed_by <> 'user') OR (model_used IS NULL)),
    CONSTRAINT work_assessments_estimated_reading_minutes_check CHECK (estimated_reading_minutes > 0),
    CONSTRAINT work_assessments_import_key_key UNIQUE (import_key),
    CONSTRAINT work_assessments_model_used_check CHECK (length(btrim(model_used)) > 0),
    CONSTRAINT work_assessments_pkey PRIMARY KEY (assessment_id),
    CONSTRAINT work_assessments_review_basis_check CHECK (review_basis IN ('metadata', 'abstract', 'excerpt', 'full_text')),
    CONSTRAINT work_assessments_value_rating_check CHECK ((value_rating >= 1) AND (value_rating <= 5)),
    CONSTRAINT work_assessments_work_id_fkey FOREIGN KEY (work_id) REFERENCES works(work_id)
);
CREATE INDEX work_assessments_latest_ai_idx ON public.work_assessments USING btree (work_id, first_seen_at DESC, assessment_id DESC) WHERE (assessed_by = 'ai');
ALTER TABLE public.work_assessments ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.work_connections (
    connection_id bigint GENERATED ALWAYS AS IDENTITY,
    from_work_id bigint NOT NULL,
    to_work_id bigint NOT NULL,
    connection_type text NOT NULL,
    explanation text NOT NULL,
    evidence text,
    review_basis text NOT NULL,
    proposed_by text NOT NULL,
    review_status text DEFAULT 'suggested' NOT NULL,
    user_comment text,
    first_seen_at timestamptz DEFAULT now() NOT NULL,
    last_updated_at timestamptz DEFAULT now() NOT NULL,
    import_key text,
    CONSTRAINT work_connections_check CHECK (from_work_id <> to_work_id),
    CONSTRAINT work_connections_connection_type_check CHECK (connection_type IN ('supports', 'challenges', 'extends', 'overlaps', 'related_topic')),
    CONSTRAINT work_connections_explanation_check CHECK (length(btrim(explanation)) > 0),
    CONSTRAINT work_connections_from_work_id_fkey FOREIGN KEY (from_work_id) REFERENCES works(work_id),
    CONSTRAINT work_connections_pkey PRIMARY KEY (connection_id),
    CONSTRAINT work_connections_proposed_by_check CHECK (proposed_by IN ('ai', 'user')),
    CONSTRAINT work_connections_review_basis_check CHECK (review_basis IN ('metadata', 'abstract', 'excerpt', 'full_text')),
    CONSTRAINT work_connections_review_status_check CHECK (review_status IN ('suggested', 'accepted', 'rejected')),
    CONSTRAINT work_connections_to_work_id_fkey FOREIGN KEY (to_work_id) REFERENCES works(work_id)
);
CREATE INDEX work_connections_from_idx ON public.work_connections USING btree (from_work_id);
CREATE INDEX work_connections_to_idx ON public.work_connections USING btree (to_work_id);
CREATE UNIQUE INDEX work_connections_import_key_idx ON public.work_connections USING btree (import_key);
ALTER TABLE public.work_connections ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.sync_runs (
    run_id uuid NOT NULL,
    started_at timestamptz DEFAULT clock_timestamp() NOT NULL,
    finished_at timestamptz,
    status text NOT NULL,
    records_fetched integer DEFAULT 0 NOT NULL,
    records_inserted integer DEFAULT 0 NOT NULL,
    records_updated integer DEFAULT 0 NOT NULL,
    error_message text,
    trigger text NOT NULL,
    dry_run boolean DEFAULT false NOT NULL,
    mode text NOT NULL,
    outcome text DEFAULT 'unfinished' NOT NULL,
    details jsonb DEFAULT '{}'::jsonb NOT NULL,
    CONSTRAINT sync_runs_check CHECK ((finished_at IS NULL) OR (finished_at >= started_at)),
    CONSTRAINT sync_runs_check1 CHECK ((finished_at IS NOT NULL) OR (status = 'failed')),
    CONSTRAINT sync_runs_check2 CHECK ((NOT dry_run) OR ((records_inserted = 0) AND (records_updated = 0))),
    CONSTRAINT sync_runs_mode_check CHECK (mode IN ('discovery_only', 'targeted_refresh')),
    CONSTRAINT sync_runs_pkey PRIMARY KEY (run_id),
    CONSTRAINT sync_runs_records_fetched_check CHECK (records_fetched >= 0),
    CONSTRAINT sync_runs_records_inserted_check CHECK (records_inserted >= 0),
    CONSTRAINT sync_runs_records_updated_check CHECK (records_updated >= 0),
    CONSTRAINT sync_runs_status_check CHECK (status IN ('success', 'partial', 'failed')),
    CONSTRAINT sync_runs_trigger_check CHECK (trigger IN ('schedule', 'manual'))
);
CREATE INDEX sync_runs_started_idx ON public.sync_runs USING btree (started_at DESC);
ALTER TABLE public.sync_runs ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.sync_state (
    pipeline text NOT NULL,
    state jsonb DEFAULT '{}'::jsonb NOT NULL,
    last_updated_at timestamptz DEFAULT now() NOT NULL,
    CONSTRAINT sync_state_pkey PRIMARY KEY (pipeline),
    CONSTRAINT sync_state_state_check CHECK (jsonb_typeof(state) = 'object')
);
ALTER TABLE public.sync_state ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.agent_runs (
    run_id bigint GENERATED ALWAYS AS IDENTITY,
    started_at timestamptz DEFAULT clock_timestamp() NOT NULL,
    finished_at timestamptz,
    status text DEFAULT 'running' NOT NULL,
    goal text NOT NULL,
    steps jsonb DEFAULT '[]'::jsonb NOT NULL,
    tokens_in bigint DEFAULT 0 NOT NULL,
    tokens_out bigint DEFAULT 0 NOT NULL,
    cost_usd numeric(14,8) DEFAULT 0 NOT NULL,
    CONSTRAINT agent_runs_check CHECK (finished_at >= started_at),
    CONSTRAINT agent_runs_cost_usd_check CHECK (cost_usd >= (0)::numeric),
    CONSTRAINT agent_runs_goal_check CHECK (length(btrim(goal)) > 0),
    CONSTRAINT agent_runs_pkey PRIMARY KEY (run_id),
    CONSTRAINT agent_runs_status_check CHECK (status IN ('running', 'completed', 'skipped', 'deferred', 'failed')),
    CONSTRAINT agent_runs_steps_check CHECK (jsonb_typeof(steps) = 'array'),
    CONSTRAINT agent_runs_tokens_in_check CHECK (tokens_in >= 0),
    CONSTRAINT agent_runs_tokens_out_check CHECK (tokens_out >= 0)
);
ALTER TABLE public.agent_runs ENABLE ROW LEVEL SECURITY;

CREATE TABLE public.agent_proposals (
    proposal_id bigint GENERATED ALWAYS AS IDENTITY,
    run_id bigint NOT NULL,
    created_at timestamptz DEFAULT clock_timestamp() NOT NULL,
    content jsonb NOT NULL,
    evidence jsonb NOT NULL,
    status text DEFAULT 'pending' NOT NULL,
    reviewed_at timestamptz,
    reviewer_note text,
    work_id bigint GENERATED ALWAYS AS (((content ->> 'work_id'))::bigint) STORED,
    CONSTRAINT agent_proposals_content_check CHECK (jsonb_typeof(content) = 'object'),
    CONSTRAINT agent_proposals_evidence_check CHECK (jsonb_typeof(evidence) = 'object'),
    CONSTRAINT agent_proposals_pkey PRIMARY KEY (proposal_id),
    CONSTRAINT agent_proposals_run_id_fkey FOREIGN KEY (run_id) REFERENCES agent_runs(run_id),
    CONSTRAINT agent_proposals_status_check CHECK (status IN ('pending', 'accepted', 'rejected')),
    CONSTRAINT agent_proposals_work_id_fkey FOREIGN KEY (work_id) REFERENCES works(work_id)
);
-- Historical proposals may lack an article. New rows must identify one.
ALTER TABLE public.agent_proposals ADD CONSTRAINT proposal_article_required CHECK ((work_id IS NOT NULL)) NOT VALID;
CREATE UNIQUE INDEX agent_proposals_one_per_work ON public.agent_proposals USING btree (work_id) WHERE (status <> 'rejected');
ALTER TABLE public.agent_proposals ENABLE ROW LEVEL SECURITY;

-- Trigger functions and their events.
CREATE FUNCTION public.archive_note_revision()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog', 'public'
AS $function$
BEGIN
 INSERT INTO public.note_history(note_id,snapshot) VALUES (OLD.note_id,to_jsonb(OLD));
 RETURN NEW;
END $function$;
REVOKE ALL ON FUNCTION public.archive_note_revision() FROM PUBLIC;

CREATE FUNCTION public.publish_reviewed_assessment()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'pg_catalog'
AS $function$
BEGIN
  INSERT INTO public.work_assessments
    (import_key, work_id, assessed_by, categories, summary, relevance_reason, value_rating,
     value_reason, review_basis, assessment_reason, model_used, estimated_reading_minutes, estimated_reading_basis)
  VALUES ('agent-proposal:' || NEW.proposal_id, NEW.work_id, 'ai',
    ARRAY[NEW.content->>'category'], NEW.content->>'summary', NEW.content->>'relevance_reason',
    (NEW.content->>'value_rating')::integer, NEW.content->>'value_reason',
    NEW.evidence->>'basis', coalesce(NEW.content->>'value_reason', NEW.content->>'ai_relevance'), NEW.content->>'model',
    (NEW.content->>'estimated_reading_minutes')::integer, NEW.content->>'estimated_reading_basis')
  ON CONFLICT (import_key) DO NOTHING;
  -- The public library already filters out unconfirmed AI scope.
  UPDATE public.works SET ai_scope = 'in_scope'
    WHERE work_id = NEW.work_id AND ai_scope IS DISTINCT FROM 'in_scope' AND ai_scope IS DISTINCT FROM 'excluded';
  RETURN NEW;
END $function$;
REVOKE ALL ON FUNCTION public.publish_reviewed_assessment() FROM PUBLIC;

CREATE FUNCTION public.stamp_last_updated_at()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
BEGIN
 NEW.first_seen_at := OLD.first_seen_at;
 NEW.last_updated_at := now();
 RETURN NEW;
END;
$function$;

CREATE TRIGGER works_updated BEFORE UPDATE ON public.works FOR EACH ROW EXECUTE FUNCTION stamp_last_updated_at();
CREATE TRIGGER authorships_updated BEFORE UPDATE ON public.authorships FOR EACH ROW EXECUTE FUNCTION stamp_last_updated_at();
CREATE TRIGGER archive_note BEFORE UPDATE ON public.reading_notes FOR EACH ROW EXECUTE FUNCTION archive_note_revision();
CREATE TRIGGER notes_updated BEFORE UPDATE ON public.reading_notes FOR EACH ROW EXECUTE FUNCTION stamp_last_updated_at();
CREATE TRIGGER assessments_updated BEFORE UPDATE ON public.work_assessments FOR EACH ROW EXECUTE FUNCTION stamp_last_updated_at();
CREATE TRIGGER connections_updated BEFORE UPDATE ON public.work_connections FOR EACH ROW EXECUTE FUNCTION stamp_last_updated_at();
CREATE TRIGGER publish_accepted_proposal AFTER UPDATE OF status ON public.agent_proposals FOR EACH ROW WHEN (OLD.status = 'pending' AND NEW.status = 'accepted') EXECUTE FUNCTION publish_reviewed_assessment();

-- Notebook projection and ID-only public favorites.
CREATE VIEW public.latest_reading_assessments WITH (security_invoker=true) AS
SELECT DISTINCT ON (work_id) work_id, note_id, assessed_at, value_rating, value_reason,
       reading_status, is_favorite, starred_at, come_back_to_it, last_updated_at
FROM public.reading_notes WHERE assessed_at IS NOT NULL AND deleted_at IS NULL
ORDER BY work_id, assessed_at DESC, note_id DESC;
CREATE VIEW library_display.favorite_reads WITH (security_barrier = true) AS
SELECT w.work_id, row_number() OVER (
    ORDER BY f.starred_at DESC NULLS LAST, w.publication_date DESC NULLS LAST, w.work_id
) AS position
FROM (SELECT DISTINCT ON (work_id) work_id, is_favorite, starred_at
      FROM public.reading_notes WHERE deleted_at IS NULL AND assessed_at IS NOT NULL
      ORDER BY work_id, assessed_at DESC, note_id DESC) f
JOIN public.works w ON w.work_id = f.work_id
JOIN LATERAL (
    SELECT a.summary FROM public.work_assessments a
    WHERE a.work_id = w.work_id AND a.assessed_by = 'ai'
    ORDER BY a.first_seen_at DESC, a.assessment_id DESC LIMIT 1
) latest ON latest.summary ~ '[^[:space:]]'
WHERE f.is_favorite
  AND w.ai_scope = 'in_scope'
  AND (w.source = 'openalex' OR (w.source = 'upload' AND w.source_url ~* '^https?://'));

COMMIT;
