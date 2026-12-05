BEGIN;
DROP INDEX public.agent_proposals_one_per_work;
CREATE UNIQUE INDEX agent_proposals_one_per_work ON public.agent_proposals(work_id) WHERE status <> 'rejected';
COMMIT;
