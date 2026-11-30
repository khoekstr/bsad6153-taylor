BEGIN;
GRANT SELECT (work_id, author_order, author_name) ON public.authorships TO library_web_reader;
CREATE POLICY web_visible_authors ON public.authorships FOR SELECT TO library_web_reader
  USING (EXISTS (SELECT 1 FROM public.works w WHERE w.work_id = authorships.work_id));
ALTER POLICY notebook_append ON public.reading_notes WITH CHECK (
  import_key LIKE 'notebook:%' AND
  (notes IS NOT NULL OR quoted_passage IS NOT NULL OR key_references IS NOT NULL OR reading_status IS NOT NULL)
);
COMMIT;
