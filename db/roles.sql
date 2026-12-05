-- Run as postgres. Safe to rerun; never put a password in this file.
-- Set login passwords separately in the Supabase SQL editor. Keep the
-- agent_writer connection string in AGENT_DATABASE_URL.
BEGIN;
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_reader') THEN
    CREATE ROLE app_reader LOGIN NOINHERIT;
  END IF;
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'agent_writer') THEN
    CREATE ROLE agent_writer LOGIN NOINHERIT;
  END IF;
END
$$;
-- New roles default to no elevated privileges. Supabase's postgres role cannot
-- explicitly alter superuser/replication/bypass flags, even to turn them off.
ALTER ROLE app_reader LOGIN NOINHERIT;
ALTER ROLE agent_writer LOGIN NOINHERIT;
-- Fail rather than silently retain unexpected membership or ownership.
DO $$
BEGIN
  IF EXISTS (SELECT FROM pg_roles r WHERE rolname IN ('app_reader','agent_writer')
             AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls
               OR EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid)
               OR EXISTS (SELECT FROM pg_class WHERE relowner = r.oid)
               OR EXISTS (SELECT FROM pg_namespace WHERE nspowner = r.oid)))
  THEN
    RAISE EXCEPTION 'Application roles must be unprivileged non-owners without role memberships';
  END IF;
END
$$;
REVOKE ALL ON SCHEMA public FROM app_reader, agent_writer;
GRANT USAGE ON SCHEMA public TO app_reader, agent_writer;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM app_reader, agent_writer;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM app_reader, agent_writer;
GRANT SELECT ON public.works, public.authorships, public.reading_notes,
  public.work_assessments, public.work_connections TO app_reader;

-- Read policies for the existing app.
DROP POLICY IF EXISTS app_reader_select ON public.works;
CREATE POLICY app_reader_select ON public.works FOR SELECT TO app_reader USING (true);
DROP POLICY IF EXISTS app_reader_select ON public.authorships;
CREATE POLICY app_reader_select ON public.authorships FOR SELECT TO app_reader USING (true);
DROP POLICY IF EXISTS app_reader_select ON public.reading_notes;
CREATE POLICY app_reader_select ON public.reading_notes FOR SELECT TO app_reader USING (true);
DROP POLICY IF EXISTS app_reader_select ON public.work_assessments;
CREATE POLICY app_reader_select ON public.work_assessments FOR SELECT TO app_reader USING (true);
DROP POLICY IF EXISTS app_reader_select ON public.work_connections;
CREATE POLICY app_reader_select ON public.work_connections FOR SELECT TO app_reader USING (true);

-- Add an explicit SELECT grant for each new data table, starting with sync_runs,
-- sync_state is introduced by migration 005; skip it on pre-migration databases.
DO $$
BEGIN
  IF to_regclass('public.sync_runs') IS NOT NULL THEN
    GRANT SELECT ON public.sync_runs TO app_reader;
    DROP POLICY IF EXISTS app_reader_select ON public.sync_runs;
    CREATE POLICY app_reader_select ON public.sync_runs FOR SELECT TO app_reader USING (true);
  END IF;
  IF to_regclass('public.sync_state') IS NOT NULL THEN
    GRANT SELECT ON public.sync_state TO app_reader;
    DROP POLICY IF EXISTS app_reader_select ON public.sync_state;
    CREATE POLICY app_reader_select ON public.sync_state FOR SELECT TO app_reader USING (true);
  END IF;
END
$$;
-- and a matching SELECT policy if RLS is enabled. Then rerun this file.
-- No blanket grants on future tables: they require an explicit access decision.
GRANT SELECT ON public.works, public.authorships, public.reading_notes,
  public.work_assessments, public.work_connections, public.sync_runs TO agent_writer;
GRANT SELECT ON public.agent_runs, public.agent_proposals TO agent_writer, app_reader;
GRANT INSERT, UPDATE ON public.agent_runs TO agent_writer;
GRANT INSERT (run_id, content, evidence) ON public.agent_proposals TO agent_writer;
GRANT UPDATE (status, reviewed_at, reviewer_note) ON public.agent_proposals TO app_reader;

DO $$
DECLARE
  table_name text;
BEGIN
  FOREACH table_name IN ARRAY ARRAY['works','authorships','reading_notes',
    'work_assessments','work_connections','sync_runs']
  LOOP
    EXECUTE format('DROP POLICY IF EXISTS agent_writer_select ON public.%I', table_name);
    EXECUTE format('CREATE POLICY agent_writer_select ON public.%I FOR SELECT TO agent_writer USING (true)', table_name);
  END LOOP;
END
$$;
DROP POLICY IF EXISTS agent_run_read ON public.agent_runs;
CREATE POLICY agent_run_read ON public.agent_runs FOR SELECT TO agent_writer, app_reader USING (true);
DROP POLICY IF EXISTS agent_run_insert ON public.agent_runs;
CREATE POLICY agent_run_insert ON public.agent_runs FOR INSERT TO agent_writer WITH CHECK (true);
DROP POLICY IF EXISTS agent_run_update ON public.agent_runs;
CREATE POLICY agent_run_update ON public.agent_runs FOR UPDATE TO agent_writer USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS proposal_read ON public.agent_proposals;
CREATE POLICY proposal_read ON public.agent_proposals FOR SELECT TO agent_writer, app_reader USING (true);
DROP POLICY IF EXISTS proposal_insert ON public.agent_proposals;
CREATE POLICY proposal_insert ON public.agent_proposals FOR INSERT TO agent_writer WITH CHECK (status = 'pending');
DROP POLICY IF EXISTS proposal_review ON public.agent_proposals;
CREATE POLICY proposal_review ON public.agent_proposals FOR UPDATE TO app_reader
  USING (status = 'pending') WITH CHECK (status IN ('accepted', 'rejected'));
COMMIT;
