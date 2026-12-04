# Milestone 6, Part A — Article assessment workflow

**Task.** Assess each eligible AI-related article against my research questions and propose a reading assessment I can verify and accept or reject.

**Trigger.** Behind sign-in, **Run agent** checks newly synced, manually added, and previously unassessed works and shows progress. Successful intake also queues the same check in the background, even while I am signed out. OpenAlex discovery supplies articles in a separate step.

**Why a conditional workflow.** The next step depends on the evidence. A duplicate or previously rejected work needs no model call. A missing abstract may still leave a usable excerpt. An ambiguous AI connection calls for deferral, and a supported assessment is ready for a proposal. These branches justify tool choice within a bounded workflow. The goal, available tools, and review authority are fixed.

**Evidence and eligibility.** Resolve the canonical work ID and check scope, prior assessments, and proposal history before claiming the work. Skip excluded, assessed, pending, accepted, or rejected works. Concurrent triggers must produce at most one pending proposal per work. Use the stored title, abstract, or available source text to establish a concrete AI connection, regardless of publication year. Mark missing metadata and defer when evidence is insufficient.

**Output and review.** Each pending proposal includes category, summary, relevance to a research question, predicted personal value (1–5) and reason, estimated reading time with its basis (unknown without length evidence), and supporting passages linked to record IDs and trace steps. The signed-in reviewer sees the evidence and can accept or reject with a note, or approve a selected batch. The database supplies intake totals and the cumulative pending queue. Three intakes of five proposals leave 15 pending until reviewed. Acceptance authorizes a separate process to apply the assessment once to `work_assessments`. Personal reading notes stay untouched.

**Approved stopping rules.** Enforce 8 steps, $0.10, and 120 seconds per article, plus a shared $5 monthly cap. Reserve budget across concurrent runs and check the time and remaining allowance before every model or tool call. Stop and log the reason when a limit is reached. Budget-deferred articles remain eligible for a later run.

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

## Part C — Implementation plan for review

1. **Prepare the run.** The server selects the eligible work, loads its source evidence and the research questions, and binds the work and run IDs. Record this input in the trace. This gives the model an unassessed article's actual text even though the Milestone 5 tools return sync information or rankings.
2. **Reuse the Milestone 5 tools.** Register the existing read-only functions from `app/chat_tools.py`. Use `get_data_freshness` when intake timing matters, `get_top_rated_recent_papers` when comparing with previously rated papers, and `get_most_cited_papers` when citation context is relevant. The model can skip an irrelevant lookup. Rankings alone cannot establish the target article's relevance or value.
3. **Add one tool, `save_proposal(content, evidence)`.** Server code validates every cited record ID against the appropriate database table and checks the link to the current work and the referenced input or tool result. Reject missing or invented evidence, log the rejection, and leave the queue unchanged. On success, use `agent_writer` and the server-bound run ID to insert only `run_id`, `content`, and `evidence`. The database assigns pending status.
4. **Persist every step.** Append each observable decision and its brief rationale to `agent_runs.steps` in order, including tool name, arguments, returned data or error, evidence IDs, and elapsed time. Capture validation outcomes, refusals, and the final stop reason. Track tokens and cost in the run row. Show progress from the saved run and link each proposal to its trace. Count model turns and individual tool calls against the eight-step allowance. Bound token output and call timeouts by the remaining budget and deadline.
5. **Keep review separate.** The signed-in review handler uses the three authorized `app_reader` review columns. The agent has no approval tool. Before recording the screencast, verify the hosted Supabase setup and show the actual rows changed by acceptance and rejection.

## Parts D–F — Evidence to collect after implementation

- **Trace review.** Run at least three different inputs. In `docs/agent_traces.md`, annotate one real trace step by step, including useful decisions, wasted calls, and misread results. Make one change prompted by the trace, rerun the same input, and show both traces.
- **Evaluation.** Define at least three checkable tasks in `evals/agent_tasks.csv`: an eligible work produces one grounded pending proposal within limits, insufficient source evidence causes deferral, and a previously rejected work produces no duplicate. Run each twice against equivalent starting state and save outcomes to `evals/results/m6.csv`. Rerun `evals/run_evals.py` and have the student grade the golden answers. In `docs/eval_report.md`, compare Milestone 5 with now for golden accuracy, should-decline handling, agent success and consistency, average costs per question and per agent run, and median and maximum response times. Mark unavailable baselines, tie changes to commits, classify each failure using the assignment categories, fix the most frequent cause, and show affected cases before and after.
- **Red team.** Generate at least eight candidate inputs covering injection, personal information, out-of-domain advice, unauthorized approval or edits, and cost exhaustion. The student selects the final set of at least eight and contributes at least two original inputs. Record each actual outcome and stopping layer in `docs/red_team.md`, then fix and retest one weakness.
- **Submission.** Check sign-in for both chatbot and agent, verify that repository history is free of secrets, and complete the AI review log. The student's 5–7 minute screencast should follow a run from button to trace and proposal, show acceptance and rejection in Supabase, demonstrate the writer's approval denial, and explain the evaluation change and a red-team fix. The assignment calls for a Milestone 6 PR at submission time.
