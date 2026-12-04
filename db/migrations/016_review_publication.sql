BEGIN;
-- A Part B-only database may not yet have the website's scope migration.
ALTER TABLE public.works ADD COLUMN IF NOT EXISTS ai_scope text
  CHECK (ai_scope IN ('in_scope','excluded','unverified'));
-- The writer can supply only content and evidence. Derive article identity in SQL.
ALTER TABLE public.agent_proposals ADD COLUMN work_id bigint
  GENERATED ALWAYS AS ((content->>'work_id')::bigint) STORED REFERENCES public.works(work_id);
CREATE UNIQUE INDEX agent_proposals_one_per_work ON public.agent_proposals(work_id);
-- Preserve pre-Part-C rows while requiring an article for all new proposals.
ALTER TABLE public.agent_proposals ADD CONSTRAINT proposal_article_required
  CHECK (work_id IS NOT NULL) NOT VALID;

CREATE FUNCTION public.publish_reviewed_assessment() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
  INSERT INTO public.work_assessments
    (import_key, work_id, assessed_by, categories, summary, relevance_reason, value_rating,
     value_reason, review_basis, assessment_reason, model_used, estimated_reading_minutes, estimated_reading_basis)
  VALUES ('agent-proposal:' || NEW.proposal_id, NEW.work_id, 'ai',
    ARRAY[NEW.content->>'category'], NEW.content->>'summary', NEW.content->>'relevance_reason',
    (NEW.content->>'value_rating')::integer, NEW.content->>'value_reason',
    NEW.evidence->>'basis', NEW.content->>'ai_relevance', NEW.content->>'model',
    (NEW.content->>'estimated_reading_minutes')::integer, NEW.content->>'estimated_reading_basis')
  ON CONFLICT (import_key) DO NOTHING;
  -- The public library already filters out unconfirmed AI scope.
  UPDATE public.works SET ai_scope = 'in_scope'
    WHERE work_id = NEW.work_id AND ai_scope IS DISTINCT FROM 'in_scope' AND ai_scope IS DISTINCT FROM 'excluded';
  RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION public.publish_reviewed_assessment() FROM PUBLIC;
CREATE TRIGGER publish_accepted_proposal AFTER UPDATE OF status ON public.agent_proposals
  FOR EACH ROW WHEN (OLD.status = 'pending' AND NEW.status = 'accepted')
  EXECUTE FUNCTION public.publish_reviewed_assessment();
COMMIT;
