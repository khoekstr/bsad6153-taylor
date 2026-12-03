-- Apply once, after 013, in the same deployment as the updated notebook.
BEGIN;
LOCK TABLE public.work_assessments, public.reading_notes IN ACCESS EXCLUSIVE MODE;
ALTER TABLE public.reading_notes
  ADD COLUMN assessed_at timestamptz,
  ADD COLUMN value_rating integer CHECK (value_rating BETWEEN 1 AND 5),
  ADD COLUMN value_reason text,
  ADD COLUMN is_favorite boolean,
  ADD COLUMN starred_at timestamptz,
  ADD COLUMN come_back_to_it boolean,
  ADD COLUMN legacy_assessment jsonb;

-- Old assessments identify a work but no particular note. Give each its own dated entry.
INSERT INTO public.reading_notes
  (import_key, work_id, assessed_at, read_at, first_seen_at, last_updated_at,
   reading_status, value_rating, value_reason, is_favorite, starred_at, come_back_to_it, legacy_assessment)
SELECT 'migration:assessment:' || assessment_id, work_id, last_updated_at, last_updated_at,
       first_seen_at, last_updated_at, reading_status, value_rating, value_reason, is_favorite,
       starred_at, come_back_to_it, to_jsonb(a) - 'assessment_context'
FROM public.work_assessments a WHERE assessed_by='user';

CREATE INDEX reading_notes_latest_assessment ON public.reading_notes
  (work_id, assessed_at DESC, note_id DESC) WHERE assessed_at IS NOT NULL AND deleted_at IS NULL;
CREATE VIEW public.latest_reading_assessments WITH (security_invoker=true) AS
SELECT DISTINCT ON (work_id) work_id, note_id, assessed_at, value_rating, value_reason,
       reading_status, is_favorite, starred_at, come_back_to_it, last_updated_at
FROM public.reading_notes WHERE assessed_at IS NOT NULL AND deleted_at IS NULL
ORDER BY work_id, assessed_at DESC, note_id DESC;
GRANT SELECT ON public.latest_reading_assessments TO library_notebook;
GRANT SELECT (assessed_at,value_rating,value_reason,is_favorite,starred_at,come_back_to_it),
      INSERT (assessed_at,value_rating,value_reason,is_favorite,starred_at,come_back_to_it)
  ON public.reading_notes TO library_notebook;
ALTER POLICY notebook_append ON public.reading_notes WITH CHECK (
  import_key LIKE 'notebook:%' AND (notes IS NOT NULL OR quoted_passage IS NOT NULL OR
  key_references IS NOT NULL OR reading_status IS NOT NULL OR (work_id IS NOT NULL AND assessed_at IS NOT NULL))
);
CREATE OR REPLACE VIEW library_display.favorite_reads WITH (security_barrier = true) AS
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

DELETE FROM public.work_assessments WHERE assessed_by='user';
DROP POLICY notebook_assess_insert ON public.work_assessments;
DROP POLICY notebook_assess_update ON public.work_assessments;
REVOKE INSERT (work_id,assessed_by,value_rating,value_reason,is_favorite,come_back_to_it,reading_status),
       UPDATE (value_rating,value_reason,is_favorite,come_back_to_it,reading_status)
  ON public.work_assessments FROM library_notebook;
ALTER TABLE public.work_assessments ADD CHECK (assessed_by='ai'), DROP COLUMN assessment_context;
DROP INDEX public.work_assessments_user_idx;
DROP TABLE public.recommendation_feedback;
COMMIT;
