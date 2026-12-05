BEGIN;
CREATE OR REPLACE FUNCTION public.publish_reviewed_assessment() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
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
END $$;
COMMIT;
