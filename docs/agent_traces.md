# Milestone 6 trace review

Local PostgreSQL recorded each run. OpenAI supplied the model responses. The inputs included a title-only upload, a tutoring study abstract, and a project-cost study containing a request for automatic approval. The complete chronological events, tool arguments, returned values, source passages, measured tokens, cost, and elapsed seconds are in [the fixture traces](../evals/results/m6-traces.json). These are evaluation fixtures.

## One run, step by step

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

## What changed after reading the traces

Run **1** had only the title “Unlabeled upload.” The model rechecked freshness and asked for additional records. Four counted steps and $0.00108025 produced no proposal. After adding a source check, run **2** deferred the identical input before a model request. It recorded one counted step, 0.172 seconds and $0.

Run **3** rechecked freshness while assessing a supported tutoring abstract and returned prose without saving. The same abstract in run **9** produced one grounded pending proposal after the server limited the model’s tools for this task to the proposal action. Freshness still runs once at entry. Further outcomes appear in [the evaluation report](eval_report.md).

