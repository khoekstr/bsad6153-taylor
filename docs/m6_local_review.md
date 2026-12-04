# Local owner review and submission

The preview database is PostgreSQL 17 in container `bsad6153-m6-preview`, bound to 127.0.0.1:55436. The configured web, notebook, reader, agent and manual-discovery connections target this instance. The model and OpenAlex calls use the existing external providers. Keys, local database passwords, the Google identity binding and OAuth configuration are in ignored local settings.

## Try the workflow

The Milestone 6 preview runs on localhost:8502 alongside the existing preview on port 8501. Google sign-in is configured for localhost:8501. Use the same browser and hostname for both. If Google returns you to port 8501, reopen port 8502 after sign-in. To restart the Milestone 6 preview from this checkout in PowerShell:

```powershell
& ..\bsad6153-taylor\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8502
```

1. Open http://localhost:8502 with the notebook owner’s Google session. Open **Agent**.
2. **Sync OpenAlex now** requests an extra discovery batch, even if the regular sync already ran today. Its result reports the number actually added. **Run agent** assesses the backlog independently.
3. Inspect the saved run and expand its trace. Compare each quoted passage and work ID with the pending proposal. Accept one proposal and reject another with a note. Refresh to confirm the decisions persist and rerun to check that reviewed works are skipped.
4. In the local database, compare the decision and the published row. The query uses the proposal’s stable publication key, so older assessments do not affect the count.

```sql
SELECT p.proposal_id, p.work_id, p.status, p.reviewer_note,
       count(a.assessment_id) AS published, max(a.assessed_by) AS assessed_by
FROM public.agent_proposals p
LEFT JOIN public.work_assessments a ON a.import_key = 'agent-proposal:' || p.proposal_id
GROUP BY p.proposal_id ORDER BY p.proposal_id;
```

## AI review log for Kara to finish

**Direct.** Kara specified manual intake, article-bound evidence, a pending proposal queue, a separate reviewer and a local test before deployment. She added an independent OpenAlex discovery button.

**Read.** Review the selection query and evidence checks in `app/assessment_agent.py`, the owner check in `app/agent_workspace.py`, and the trigger in migration 016. The application roles retain the Part B grants.

**Verify.** Local checks observed four role denials, one publication after repeated acceptance, zero after rejection, six successful agent trials after a trace-driven fix, and a passing retest of the unrelated repair request. The app, sync, script and evaluation regression suites passed 97 tests with their PostgreSQL checks enabled. Both Streamlit review buttons saved the note, and the resulting assessment counts were one and zero. A signature scan of the local project and milestone histories found no private-key headers, high-confidence project API keys or long embedded PostgreSQL passwords. Kara can record which checks she personally reproduced.

**Decide.** Kara chose a single manual batch with shared limits and approval before publication. Record the final decisions after the local walkthrough.

## Submission items requiring Kara

Grade the 15 answers in the private golden-results CSV and complete the comparison table. Select the final red-team set, contribute two original cases, and review the recorded outcomes. Record the required 5–7 minute screencast in your own words. Cover the run, trace, one acceptance and one rejection, changed rows, writer denial, evaluation change and red-team fix. The hosted Supabase demonstration and PR belong to submission after local approval. The 7.1 Case Brief and 7.3 Governance & User Test Review are separate assignments.

