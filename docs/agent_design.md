# Article assessment workflow

**Task.** Propose an evidence-backed reading assessment for each eligible AI-related article in Kara’s library.

**Trigger and intake.** The signed-in owner opens Admin View, sees the counts pending assessment and approval, checks the articles to include, and clicks Assess Selected Articles. Retrieve articles from OpenAlex runs an extra discovery batch independently. Scheduled and manual discovery use a readable abstract when available, otherwise they try the publisher article or PDF and save the extracted passage and source URL. A candidate without either is skipped. The source check requires twelve words including six distinct words; semantic sufficiency is checked during assessment. Link or PDF additions also require a source preview and explicit confirmation before insertion. Pending proposals and published assessments are excluded from the intake queue. A successful sync with zero additions can leave older work to assess.

**Conditional workflow.** A fixed database query excludes assessed, excluded, and works with pending or accepted proposals. The server supplies the remaining article’s title, abstract or stored source excerpt, and the research questions. Missing source material or an unsupported AI connection leads to deferral. The model evaluates the passage and chooses whether it supports a proposal. The existing freshness tool runs once; ranked library lists cannot establish the findings of an unassessed paper.

**Output and review.** The model’s only write tool is `save_proposal(content, evidence)`. The server binds the work and run, checks the cited ID and quotation against the input and current database record, and records the validation result. The writer inserts only run ID, content and evidence. PostgreSQL assigns pending and enforces one pending or accepted proposal per work. Each proposal contains four model-generated fields: category, AI summary, personal value rating (1–5), and reason for that rating. The server records evidence separately and estimates reading time when a page range supports one. The private queue spans all runs. Accept or Reject records the owner’s decision and optional note through the three authorized reviewer columns. A pending-to-accepted trigger publishes a single AI assessment in that transaction and confirms scope for the existing public library filter. Reject preserves the reviewed proposal and returns its article to the queue for a fresh attempt on a later manual run.

**Should this be an agent?** I chose a bounded, conditional AI workflow rather than a fully autonomous agent. SQL and Python handle predictable tasks such as identifying eligible articles, validating source material, enforcing limits, and saving proposals. The LLM is used where judgment is needed: evaluating AI relevance, summarizing research, assigning categories, and estimating personal reading value. The workflow can defer an article or create a proposal depending on the available evidence. A more autonomous agent would introduce unnecessary complexity, cost, and risk without providing significant additional value for this task.

**Limits.** The whole manual batch has eleven model/tool steps, $0.10, and 120 seconds. This allows the freshness check and up to five assess-and-save attempts per run. Admission reserves the run allowance against the $5 monthly agent cap across concurrent runs. Each call requires sufficient remaining time and budget. The trace stores inputs, decisions, calls, results, validation or failure, token usage, estimated cost and the stop reason. Unprocessed works remain eligible. Selection gives previously untouched works priority over earlier deferrals.

## Part B — Database role proof

For an existing database, apply `db/migrations/015_agent_tables.sql` once, then run `db/roles.sql` as the owner. A fresh database uses `db/schema.sql` followed by `db/roles.sql`. Set the `agent_writer` password in the Supabase SQL editor and store its connection string in `AGENT_DATABASE_URL`.

These transcripts come from an isolated PostgreSQL 17 database with the project schema, grants, and row-level policies applied. Each session connected directly as the named login. The agent created fixture run 1 and proposal 1 using the allowed columns. PostgreSQL generated both IDs and returned `pending`. Each permission test ran in its own transaction. SQLSTATE `42501` means insufficient privilege.

### Connected as agent_writer

```text
SELECT session_user, current_user;
agent_writer|agent_writer
BEGIN;
BEGIN
DELETE FROM public.works WHERE work_id = 1;
ERROR:  permission denied for table works
\echo SQLSTATE :SQLSTATE
SQLSTATE 42501
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
UPDATE public.agent_proposals SET status = 'accepted' WHERE proposal_id = 1;
ERROR:  permission denied for table agent_proposals
\echo SQLSTATE :SQLSTATE
SQLSTATE 42501
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
INSERT INTO public.agent_proposals (run_id, content, evidence, status)
VALUES (1, '{}', '{}', 'accepted');
ERROR:  permission denied for table agent_proposals
\echo SQLSTATE :SQLSTATE
SQLSTATE 42501
ROLLBACK;
ROLLBACK
```

### Connected as app_reader

The second transaction exercises the permitted review on the same row. The final query checks its status after rollback.

```text
SELECT session_user, current_user;
app_reader|app_reader
BEGIN;
BEGIN
UPDATE public.agent_proposals SET content = '{}' WHERE proposal_id = 1;
ERROR:  permission denied for table agent_proposals
\echo SQLSTATE :SQLSTATE
SQLSTATE 42501
ROLLBACK;
ROLLBACK
BEGIN;
BEGIN
UPDATE public.agent_proposals SET status = 'accepted', reviewed_at = now(), reviewer_note = 'test'
WHERE proposal_id = 1 RETURNING status;
accepted
UPDATE 1
ROLLBACK;
ROLLBACK
SELECT status FROM public.agent_proposals WHERE proposal_id = 1;
pending
```


## Part C verification

On isolated PostgreSQL 17, all four role-denial statements above returned 42501 again. Direct agent writes to assessments and public reads of pending proposals were also denied. Acceptance followed by an identical retry produced one assessment with AI attribution. Rejected proposals produced zero. The manual OpenAlex handler committed five articles to the local preview. The original Part B permissions proof predates the Part C article-ID constraint; use a real work ID in content when preparing new proposal fixtures.

[Trace review](agent_traces.md) · [Evaluation](eval_report.md) · [Red-team results](red_team.md)
