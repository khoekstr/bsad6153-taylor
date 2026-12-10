# Part E · Whole-system evaluation

The starting queue screenshot shows seven pending articles. The owner expects two relevance declines and five assessable articles. Both articles triggered the expected AI-relevance decline in both E1 runs. Two popups document the first run. The owner reported the repeat and kept both articles. The removal confirmation then displayed both titles. The owner canceled the first confirmation, reopened removal for the same pair and confirmed. The app displayed “Removed 2 articles.” The owner observed the pending count fall from seven to five. This verifies the reported UI outcome; the identities of the five remaining rows and database records were not independently checked. The four repeated workflow tasks covered decline, assessment, approval and rejection. Both approvals and both confirmed rejections succeeded. Removal and sync were supplemental checks performed once each. Sync added five articles, taking the queue from three to eight. The [earlier report](https://github.com/khoekstr/bsad6153-taylor/blob/c2f4a4b/docs/eval_report.md) records a separate six-trial evaluation, its original criteria, timing baseline and prior fix.

E.3 ran all 15 golden questions against the hosted library using the read-only app_reader account. The evaluated connection matched the recorded final elapsed times and counted steps for batches 3–7. The private answers and SQL references are in `data/evals/m6-part-e-golden.csv`. I personally reviewed and graded all 15 golden-question responses against the reference SQL results and expected behavior. All 15 grades and reasons are recorded in the private results file.

## Milestone comparison

| Metric | Milestone 5 | Milestone 6 Part E |
|---|---:|---:|
| Golden-question accuracy | 5.5/15 (36.7%) | 5/15 (33.3%) |
| Correct declines on Q13–Q15 | 1/3 (33.3%) | 1/3 (33.3%) |
| Agent task success | No agent | 4/5 runs passed (80%, batches 3–7; includes one supplemental reassessment) |
| Agent consistency | No agent | Same-input decline passed 2/2 times. Across two different assessment pairs, one batch failed and one passed. |
| Average cost per golden question | $0.001054 | $0.001069 |
| Average cost per agent run | No agent | Approximately $0.00076 across batches 3–7, using displayed costs |
| Median / maximum golden response time | 8.383 / 9.927 s | 9.693 / 12.705 s |
| Median / maximum agent response time | No agent | 3.098 / 9.380 s across batches 3–7 |

Use the [Milestone 5 grading rule](eval_m5.md). Award one point for correct answers and correct declines, half for partial credit and zero otherwise. Divide by all 15 questions. Score agent runs against every criterion in [the task sheet](../evals/agent_tasks.csv). Report whether each repeated workflow task passed both times, with the inputs identified. Different articles measure consistency across cases. Same-input repeatability requires the same articles and equivalent starting state. Report approval, rejection, removal and sync separately from model-assisted assessment success, cost and latency.

The half-point drop came from two grading changes. Q07 lost one point: Milestone 5 credited the decline, while this run was graded against the SQL result of 50 qualifying authors. Q13 gained half a point for correctly declining the trustworthiness ranking and supplying accurate article citation counts, though it offered an unsupported author lookup. Q14 earned the only full-credit decline. These differences do not establish a code regression.

An owner who disagrees with an assessment can reject the proposal, return the article to the queue, and select it for a fresh assessment. In this trial, the owner ran the assessment again and received a new proposal for review. On reassessment after rejection, *Conclusion: Love as the Human Specificity and Artificial Intelligence at Its Service* again received 4/5. Its category changed from Information in the two-article batch to Society in the single-article run. The first screenshot showed a collapsed summary, so comparison of the prose awaits the earlier tool trace.

**December 7 follow-up.** Kara also retested the bookmark toggle on the live site after PR #18 merged and reported that it worked.

## Failures and retest

Record one primary cause per failed run or missed golden question, including partial credit. Use missing data, stale data, wrong tool, bad parameters, tool or SQL bug, model misreading a correct result, should have declined, or answered beyond the data.

| Question or run | Failed criterion and evidence | Primary cause | Before grade or outcome | Fix commit | After grade or outcome and evidence |
|---|---|---|---|---|---|
| E4, run 1 · Breaking the vicious cycle | Trace event 9 requested save_proposal for work 4746 with evidence from the abstract and a proposed rating of 4/5. Event 10 deferred the work because the passage was missing from the supplied source or current work. Event 11 closed the batch. | Bad parameters. The stored abstract says “through institutionalised” and the submitted evidence begins “by institutionalised”. The quote failed the verbatim passage check. | 1 of 2 proposals saved. The AI literacy article reached pending approval with a 5/5 rating. | `e4a114a` | Regression test verified that selecting an abstract passage saves the stored wording, including “through institutionalised”. December 7 update: after PR #18 merged, Kara reassessed work 4746 on the live site and reported success. |

### Golden-question failure classification

| Questions | Primary cause | Evidence |
|---|---|---|
| Q01 | Answered beyond the data | The ratings tool did not establish the reading-history claim. |
| Q03, Q04 | Wrong tool | Citation rankings and freshness checks could not retrieve owner notes or linked works. |
| Q05 | Wrong tool | Citation results omitted category totals. |
| Q06, Q07, Q08 | Wrong tool | Recent and cited paper lists could not aggregate authors across the library. |
| Q10 (partial) | Wrong tool | A recent ranking supplied examples but no comparison period. |
| Q11 | Model misreading a correct result | A missing metadata-check date was interpreted as a missing AI assessment. |
| Q13 (partial), Q15 | Answered beyond the data | Q13 offered author names absent from the results. Q15 inferred consensus from titles. |

Across the eleven missed or partial golden answers and one failed assessment batch, seven involved the wrong tool, three answered beyond the data, one misread a correct result and one supplied bad parameters. The most common cause includes gaps in the available tool set. 

**December 7 evidence note.** The [repeated-lookup fix](https://github.com/khoekstr/bsad6153-taylor/commit/aa52bdb) stops a repeated chatbot lookup. The seven wrong-tool grades above concern missing coverage for notes, categories, authors, and period comparisons. The available run records do not establish a before/after improvement for those seven questions. The published scores remain tied to the original run.

The mean golden cost rose about $0.000015 per question. Median latency increased 1.310 seconds and maximum latency increased 2.778 seconds. The two runs do not isolate a causal commit for these changes.

## 7.3 follow-up · Reading activity regression checks

Results pending. These checks apply to the planned reading-activity lookup and do not change the historical Milestone 5 or 6 grades. Use the corrected Q01 reference from the database cleanup and compare against the same data snapshot. Record the tested commit and actual outcomes here after implementation.

| Check | Expected result |
| --- | --- |
| Q01 as the signed-in owner | Return up to ten papers whose latest AI interest rating is 5/5, newest first with a consistent ID tie-break. Label them “No reading activity recorded.” |
| Bookmarks and notes | A bookmark alone keeps a paper eligible. Active reading activity excludes it. A soft-deleted note alone does not exclude it. |
| Required query unavailable even though ratings are available | Return a fixed decline and omit reading-status claims. |
| Required query succeeds with zero matches | Report zero matches. |
| Instructor and signed-out visitor | The instructor can use normal chat but cannot query the owner’s reading activity. The signed-out visitor cannot use chat. Private notebook text stays out of responses and traces. |
| Q02 as a regression check | The recent ratings lookup still works without a reading-activity filter. |
