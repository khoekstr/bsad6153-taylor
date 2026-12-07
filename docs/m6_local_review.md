# Local owner review and submission

The preview database is PostgreSQL 17 in container `bsad6153-m6-preview`, bound to 127.0.0.1:55436. The configured web, notebook, reader, agent and manual-discovery connections target this instance. The model and OpenAlex calls use the existing external providers. Keys, local database passwords, the Google identity binding and OAuth configuration are in ignored local settings.

## Try the workflow

The Milestone 6 preview and the Google sign-in callback both use localhost:8501. To restart the Milestone 6 preview from this checkout in PowerShell:

```powershell
& ..\bsad6153-taylor\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8501
```

1. Open http://localhost:8501 with the notebook owner’s Google session. Open **Admin View**.
2. **Retrieve articles from OpenAlex** requests an extra discovery batch, even if the regular sync already ran today. Its result reports the number actually added. Select up to five articles and click **Start AI Assessment**. Each run has eleven steps, a $0.10 cost limit, and a 120-second deadline.
3. Inspect the saved run and expand its trace. Compare each quoted passage and work ID with the pending proposal. Approve one proposal and reject another. Refresh to confirm that approval publishes one assessment and rejection returns the article to the assessment queue. A later run may propose a new assessment for the rejected article.
4. In the local database, compare the decision and the published row. The query uses the proposal’s stable publication key, so older assessments do not affect the count.

```sql
SELECT p.proposal_id, p.work_id, p.status, p.reviewer_note,
       count(a.assessment_id) AS published, max(a.assessed_by) AS assessed_by
FROM public.agent_proposals p
LEFT JOIN public.work_assessments a ON a.import_key = 'agent-proposal:' || p.proposal_id
GROUP BY p.proposal_id ORDER BY p.proposal_id;
```

## AI's recommended review log 

**Direct.** Kara specified manual intake, article-bound evidence, a pending proposal queue, a separate reviewer and a local test before deployment. She added an independent OpenAlex discovery button.

**Read.** Review the selection query and evidence checks in `app/assessment_agent.py`, the owner check in `app/agent_workspace.py`, and the trigger in migration 016. The application roles retain the Part B grants.

**Verify.** Local checks observed four role denials, one publication after repeated acceptance, zero after rejection, six successful agent trials after a trace-driven fix, and a passing retest of the unrelated repair request. The app, sync, script and evaluation regression suites passed 97 tests with their PostgreSQL checks enabled. Both Streamlit review buttons saved the note, and the resulting assessment counts were one and zero. A signature scan of the local project and milestone histories found no private-key headers, high-confidence project API keys or long embedded PostgreSQL passwords. Kara can record which checks she personally reproduced.

**Decide.** Kara chose manual batches of up to five selected articles, approval before publication, and a fresh attempt after rejection. Record the final decisions after the local walkthrough.

## Submission items requiring Kara

Grade the 15 answers in the private golden-results CSV and complete the comparison table. Select the final red-team set, contribute two original cases, and review the recorded outcomes. Record the required 5–7 minute screencast in your own words. Cover the run, trace, one acceptance and one rejection, changed rows, writer denial, evaluation change and red-team fix. The hosted Supabase demonstration and PR belong to submission after local approval. The 7.1 Case Brief and 7.3 Governance & User Test Review are separate assignments.

## Status update — December 7, 2026

Milestone 6 has been completed and submitted. The evaluation reruns, personal grading, repeated agent tests, and red-team review are complete.

The original checklist above is retained as a historical record of the local development and verification process.
