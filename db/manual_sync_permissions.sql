-- Run after creating the manual_sync login. No password belongs in this file.
BEGIN;
GRANT USAGE ON SCHEMA public TO manual_sync;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.works, public.authorships TO manual_sync;
GRANT SELECT, INSERT, UPDATE ON public.sync_runs, public.sync_state TO manual_sync;
GRANT SELECT (work_id) ON public.work_assessments TO manual_sync;
GRANT SELECT (work_id, status), DELETE ON public.agent_proposals TO manual_sync;
GRANT SELECT (work_id), DELETE ON public.reading_notes TO manual_sync;
GRANT SELECT (from_work_id, to_work_id), DELETE ON public.work_connections TO manual_sync;

DROP POLICY IF EXISTS manual_sync_sources ON public.works;
CREATE POLICY manual_sync_sources ON public.works TO manual_sync USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS manual_sync_authors ON public.authorships;
CREATE POLICY manual_sync_authors ON public.authorships TO manual_sync USING (true) WITH CHECK (true);

DROP POLICY IF EXISTS manual_sync_history ON public.sync_runs;
CREATE POLICY manual_sync_history ON public.sync_runs TO manual_sync
  USING (trigger = 'manual') WITH CHECK (trigger = 'manual');
DROP POLICY IF EXISTS manual_sync_state ON public.sync_state;
CREATE POLICY manual_sync_state ON public.sync_state TO manual_sync
  USING (pipeline IN ('openalex_library', 'owner_removed_identifiers'))
  WITH CHECK (pipeline IN ('openalex_library', 'owner_removed_identifiers'));

DROP POLICY IF EXISTS manual_sync_check_assessments ON public.work_assessments;
CREATE POLICY manual_sync_check_assessments ON public.work_assessments FOR SELECT TO manual_sync USING (true);
DROP POLICY IF EXISTS manual_sync_check_proposals ON public.agent_proposals;
CREATE POLICY manual_sync_check_proposals ON public.agent_proposals FOR SELECT TO manual_sync USING (true);
DROP POLICY IF EXISTS manual_sync_remove_rejected ON public.agent_proposals;
CREATE POLICY manual_sync_remove_rejected ON public.agent_proposals FOR DELETE TO manual_sync USING (status = 'rejected');
DROP POLICY IF EXISTS manual_sync_note_cleanup ON public.reading_notes;
CREATE POLICY manual_sync_note_cleanup ON public.reading_notes TO manual_sync USING (true);
DROP POLICY IF EXISTS manual_sync_connection_cleanup ON public.work_connections;
CREATE POLICY manual_sync_connection_cleanup ON public.work_connections TO manual_sync USING (true);
COMMIT;
