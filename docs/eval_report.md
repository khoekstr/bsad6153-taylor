# Milestone 6 evaluation

The six recorded agent trials ran against isolated PostgreSQL with the configured OpenAI model. Each task started with the same relevant article state in both repetitions. A1 used an unassessed manual upload after a successful zero-addition sync. A2 had a title without a supporting passage. A3 had a rejected proposal under the earlier final-rejection workflow. The six outcomes met the criteria recorded at that time. Rejection now returns an article to the queue for another attempt, so the A3 results do not verify the current behavior. [Tasks](../evals/agent_tasks.csv) · [Final results](../evals/results/m6.csv)

| Metric | Milestone 5 | Milestone 6 local |
|---|---:|---:|
| Golden accuracy, student-graded | 5.5/15 (36.7%) | Awaiting Kara’s grades |
| Golden should-decline, student-graded | 1/3 | Awaiting Kara’s grades |
| Agent task success in recorded trials | No agent | 6/6 under the earlier rejection rule |
| Agent consistency in recorded trials | No agent | 3/3 tasks had the earlier expected outcome twice |
| Mean cost per golden question | $0.001054 | $0.000735 |
| Mean cost per agent run | No agent | $0.000229 |
| Median / maximum golden response time | 8.383 / 9.927 s | 3.741 / 8.250 s |
| Median / maximum agent run time | No agent | 0.078 / 6.297 s |

All 15 golden questions were rerun with `evals/run_evals.py`. The private grading file is `data/evals/m6-golden.csv`. Fill in `grade` and `grade_reason` against the reference results, then compute accuracy using the same full- and half-credit rule as Milestone 5. The local preview contained five OpenAlex discoveries and three fixture uploads at measurement time, with no reviewed assessments. Empty reference results and fewer tool records materially change this comparison. The golden timing and cost differences cannot be attributed to an agent change.

## Failure classification and retest

In the first six trials, both A1 runs used the wrong tool, repeating a freshness lookup before returning prose. Both A3 trials then lacked the rejected proposal required by their setup. These two downstream trials had missing data and cannot establish duplicate prevention. A2 passed twice. Restricting the assessment call to the relevant save tool fixed both A1 trials. With an actual rejected proposal as input, both A3 reruns skipped it without a model call. Local implementation commit `aa4a14e` contains the narrower assessment tool set, the source check and the bounded runner. Milestone 6 started this work at `6d8d927`. [Before](../evals/results/m6-before.csv) · [After](../evals/results/m6.csv)

The owner’s golden failure classifications and final scores depend on the owner’s grading. The local reference SQL returned zero rows on Q01–Q04 and Q06–Q07. Check the answer against each reference before assigning a cause. Q05, Q08, and Q10 had reference rows but the chatbot reported insufficient data. Its available tools lack the corresponding topic aggregation, author aggregation, and period comparison. Q13–Q15 are the three intended decline cases. [Milestone 5 baseline](eval_m5.md)

