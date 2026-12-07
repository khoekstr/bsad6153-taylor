-- Website access through migration 019. Run inside the setup transaction after the two logins exist.
GRANT USAGE ON SCHEMA public TO library_web_reader, library_notebook;
GRANT USAGE ON SCHEMA library_display TO library_web_reader;

GRANT SELECT ON library_display.favorite_reads TO library_web_reader;
GRANT SELECT ON public.latest_reading_assessments TO library_notebook;
GRANT SELECT ON public.note_history TO library_notebook;
GRANT SELECT ON public.work_assessments TO library_notebook;
GRANT SELECT ON public.work_connections TO library_notebook;
GRANT SELECT (author_name, author_order, work_id)
    ON public.authorships TO library_web_reader;
GRANT INSERT (assessed_at, come_back_to_it, import_key, is_favorite, key_references, notes,
       quoted_passage, read_at, reading_status, starred_at, value_rating, value_reason, work_id)
    ON public.reading_notes TO library_notebook;
GRANT SELECT (assessed_at, come_back_to_it, deleted_at, first_seen_at, import_key, is_favorite,
       key_references, last_updated_at, note_id, notes, quoted_passage, read_at, reading_status,
       starred_at, stopped_reason, value_rating, value_reason, work_id)
    ON public.reading_notes TO library_notebook;
GRANT UPDATE (deleted_at, key_references, notes, quoted_passage)
    ON public.reading_notes TO library_notebook;
GRANT SELECT (dry_run, finished_at, mode, outcome, status)
    ON public.sync_runs TO library_web_reader;
GRANT SELECT (assessed_by, assessment_id, categories, first_seen_at, relevance_reason,
       review_basis, summary, value_rating, value_reason, work_id)
    ON public.work_assessments TO library_web_reader;
GRANT SELECT (doi, openalex_id, source_url, title, work_id)
    ON public.works TO library_notebook;
GRANT SELECT (abstract, doi, first_seen_at, is_retracted, openalex_id, openalex_topic,
       publication_date, publication_name, source, source_url, title, work_id)
    ON public.works TO library_web_reader;

DROP POLICY IF EXISTS web_visible_authors ON public.authorships;
CREATE POLICY web_visible_authors ON public.authorships FOR SELECT TO library_web_reader
  USING (EXISTS (SELECT 1 FROM public.works w WHERE w.work_id = authorships.work_id));

DROP POLICY IF EXISTS notebook_history ON public.note_history;
CREATE POLICY notebook_history ON public.note_history FOR SELECT TO library_notebook
    USING (true);

DROP POLICY IF EXISTS notebook_append ON public.reading_notes;
CREATE POLICY notebook_append ON public.reading_notes FOR INSERT TO library_notebook
    WITH CHECK (
  import_key LIKE 'notebook:%' AND (notes IS NOT NULL OR quoted_passage IS NOT NULL OR
  key_references IS NOT NULL OR reading_status IS NOT NULL OR (work_id IS NOT NULL AND assessed_at IS NOT NULL))
);

DROP POLICY IF EXISTS notebook_edit ON public.reading_notes;
CREATE POLICY notebook_edit ON public.reading_notes FOR UPDATE TO library_notebook
    USING (true)
    WITH CHECK (true);

DROP POLICY IF EXISTS notebook_read ON public.reading_notes;
CREATE POLICY notebook_read ON public.reading_notes FOR SELECT TO library_notebook
    USING (true);

DROP POLICY IF EXISTS web_discovery_history ON public.sync_runs;
CREATE POLICY web_discovery_history ON public.sync_runs FOR SELECT TO library_web_reader
  USING (status = 'success' AND NOT dry_run AND mode = 'discovery_only'
         AND outcome = 'completed' AND finished_at IS NOT NULL);

DROP POLICY IF EXISTS notebook_assess_read ON public.work_assessments;
CREATE POLICY notebook_assess_read ON public.work_assessments FOR SELECT TO library_notebook
    USING (true);

DROP POLICY IF EXISTS web_public_assessments ON public.work_assessments;
CREATE POLICY web_public_assessments ON public.work_assessments FOR SELECT TO library_web_reader
  USING (assessed_by = 'ai' AND EXISTS (
    SELECT 1 FROM public.works w WHERE w.work_id = work_assessments.work_id
  ));

DROP POLICY IF EXISTS notebook_connections ON public.work_connections;
CREATE POLICY notebook_connections ON public.work_connections FOR SELECT TO library_notebook
    USING (true);

DROP POLICY IF EXISTS notebook_paper_links ON public.works;
CREATE POLICY notebook_paper_links ON public.works FOR SELECT TO library_notebook
    USING (true);

DROP POLICY IF EXISTS web_curated_collection ON public.works;
CREATE POLICY web_curated_collection ON public.works AS RESTRICTIVE
    FOR SELECT TO library_web_reader
    USING (ai_scope = 'in_scope');

DROP POLICY IF EXISTS web_public_works ON public.works;
CREATE POLICY web_public_works ON public.works FOR SELECT TO library_web_reader
  USING (source = 'openalex' OR (source = 'upload' AND source_url ~* '^https?://'));
