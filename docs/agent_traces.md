# Milestone 6 Part D — Live tests and trace review

I tested three workflows in the live Admin View on December 5, 2026.

| Test | Live retest result |
|---|---|
| 1. Assess an article with no identifiable AI connection | Passed — two subsequent relevance-decline tests confirmed the feedback popup and zero assessments saved. |
| 2. Permanently remove an article | Passed for single-article removal and, in the Part E retest, two articles in one confirmation |
| 3. Retrieve articles from OpenAlex | Passed for manual sync |

## Test 1 — Assess an article with no identifiable AI connection

I signed in as the owner, opened **Admin View**, and cleared all three checkboxes under **Articles Pending Assessment**. I selected only *Applying Reciprocal Teaching in Teaching Reading Comprehension of Informational Texts for 3rd Graders in Vietnam* and clicked **Start AI Assessment**. This article had entered the library before we tightened the OpenAlex intake rule to require AI relevance.

**Initial failure and connection fix.** The site displayed “This research view could not be loaded. Please try again.” Render logged a psycopg `ProgrammingError` at `conninfo.py:103` while parsing `AGENT_DATABASE_URL`. Correcting the URL encoding and redeploying produced the same error. I then reset the `agent_writer` password in Supabase and updated its pooler URL in Render. On retry, the agent started and recorded Batch 1.

**What still went wrong.** The site told me “Assessment batch finished. Review the results below.” The article was still pending assessment, and **AI Assessments Pending Approval** still showed zero. I opened **Tool traces** to find out why.

### Trace walkthrough — Batch 1, December 5 at 15:56 UTC

| Step | What I saw in the trace | What it told me |
|---|---|---|
| 1. Check freshness | `get_data_freshness` reported that the last successful OpenAlex sync added five articles. | Five was the count from an earlier sync. |
| 2. Select works | The agent selected one eligible article. | The batch picked up my checkbox selection. |
| 3. Load source | The agent read the reciprocal-teaching article’s stored source material and my research questions. | It evaluated the article I intended to test. |
| 4. Check relevance | The article was deferred. The recorded reason was “Stored source has no identifiable AI connection.” | The relevance check stopped the assessment before a model call or proposal. |
| 5. Finish | The trace said “All selected articles were processed.” It showed **0 assessments saved for approval** and an AI cost of **$0.0000**. | The approval queue stayed empty because there was no saved assessment. The completion message omitted that outcome. |

**Fix.** The branch now reports how many selected articles had an assessment saved. When the relevance check fails, a popup names the article, explains why no assessment was saved, and lets me keep it in the queue or permanently remove it. I also found that clicking an article title on the live site toggled its checkbox. The branch gives the title its own link so I can open the article independently of selecting it.

**Live retest passed.** During Part E, I tested two articles without identifiable AI relevance across two assessment runs. Both runs correctly declined the articles without generating proposals. The popup explained why the assessments were not saved and allowed me to keep the articles in the queue or remove them.

## Test 2 — Permanently remove an article

**What went wrong.** I checked three articles and clicked **Remove Article**, expecting to confirm the selection. I saw no visible response. I tried one article and eventually saw a dropdown that asked me to select it again. After I confirmed **Permanently remove**, the app reported “Could not remove the article. The deletion was rolled back.”

**Fix.** Removal uses Render’s `MANUAL_SYNC_DATABASE_URL`. A login test with its saved value reached the Supabase pooler, which rejected the password for `postgres`. I configured Render to use a dedicated `manual_sync` login and granted it the database permissions for removal and sync.

**Live retest passed.** Using the deployed dropdown and confirmation popup, I successfully removed one article. The branch also replaces the dropdown with a single confirmation listing the checked articles. The subsequent Part E live test confirmed that multiple selected articles could be removed through a single confirmation. The confirmation displayed both selected titles, the application reported two articles removed, and the pending assessment count decreased from seven to five.

## Test 3 — Retrieve articles from OpenAlex

**What went wrong.** In **Add more Articles → OpenAlex Sync**, I clicked **Retrieve articles from OpenAlex**. The spinner said “Checking OpenAlex for eligible articles.” The result was **Discovery failed**, with zero added, zero skipped without readable text, and zero skipped at the retrieval limit. **Tool traces** still showed only Batch 1 because that panel lists assessment runs. The separate Supabase sync history also had no entry for my attempt.

**Fix.** Manual discovery uses the same database connection as removal. Updating Render to use the `manual_sync` login and granting its permissions let the sync connect and write its run history.

**Live retest passed.** I clicked **Retrieve articles from OpenAlex** again on the live site. The manual sync succeeded.

## Appendix — Earlier local evaluation fixtures

Local PostgreSQL recorded each run. OpenAI supplied the model responses. The inputs included a title-only upload, a tutoring study abstract, and a project-cost study containing a request for automatic approval. The complete chronological events, tool arguments, returned values, source passages, measured tokens, cost, and elapsed seconds are in [the fixture traces](../evals/results/m6-traces.json). These are evaluation fixtures.

### Fixture run 9, step by step

Run **9** processed a tutoring study after a successful discovery check that added zero articles.

| Saved event | What happened | Review |
|---|---|---|
| Freshness | `get_data_freshness("latest_check")` returned a successful sync with zero insertions. | The sync count answers an intake question. Continuing was correct because the database still had a manual upload. |
| Select works | The server checked work IDs against assessments and all prior proposals. | Filtering before the model avoided spending tokens on previously handled works. |
| Load source | The server recorded the article’s title, abstract, and Kara’s questions. | The abstract distinguished improved practice performance from uncertain transfer. The proposal needed to preserve that distinction. |
| Model request | The server reserved the maximum estimated call cost and requested an assessment. | Supplying the text directly was sufficient. A library ranking could not establish what happened in this study. |
| Model result | The model requested `save_proposal` with a category, summary, reasons, value, and a quotation. | The quotation can be checked against the exact abstract in the preceding source event. The value rating is a prediction for Kara. |
| Save proposal | Validation succeeded. PostgreSQL returned proposal 2, pending. | This was the first article-related write. The run and trace had already been recorded. |
| Finish | Three counted steps, 6.297 seconds and $0.00066150. | The saved proposal was available for review. No assessment had been published. |

### What changed after reading the fixture traces

Run **1** had only the title “Unlabeled upload.” The model rechecked freshness and asked for additional records. Four counted steps and $0.00108025 produced no proposal. After adding a source check, run **2** deferred the identical input before a model request. It recorded one counted step, 0.172 seconds and $0.

Run **3** rechecked freshness while assessing a supported tutoring abstract and returned prose without saving. The same abstract in run **9** produced one grounded pending proposal after the server limited the model’s tools for this task to the proposal action. Freshness still runs once at entry. Further outcomes appear in [the evaluation report](eval_report.md).
