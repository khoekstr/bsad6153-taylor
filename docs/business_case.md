# Final business case | AI Research Discovery

## 1. Executive summary

About twice a week I decide what AI research is worth my time, and I used to look through YouTube, LinkedIn, Google and OpenAlex with little confidence in what I found. I built a research library with filters, a private notebook, a chatbot and an agent that drafts reading assessments for my review. My logged median reading decision fell from 6 minutes to 1 minute, and the chatbot earned 5/15 on the final evaluation. My December project API spend through December 10 was $0.11, including testing. I recommend keeping the library in a small pilot, with the agent limited to owner review and chat held back from wider use. [Decision logs](#8-my-measured-verdict) · [Evaluation](eval_report.md) · [API spend](#5-measured-cost)

## 2. Problem and workflow

I started out looking for better AI news. I realized I also wanted to go to the source, remember what I’d read and return to ideas that interested me. Now I start in Recent Publications or narrow the library in Explore, check the source, then save my reading progress or notes. The library helps me decide what to read. I still have to judge the paper for myself. [Implementation Brief](implementation_brief.md#1-workflow-and-baseline) · [Usage log](usage_log.md)

## 3. Should this use AI?

| Option from my brief | What I learned |
| --- | --- |
| Keep my existing tools | Search and feeds work, with notes scattered across tools. I spent 30 minutes exploring OpenAlex to choose a paper. [Baseline](baseline_log.md) |
| Use data and SQL | Filters and saved reading history give me a repeatable workflow. I used the data views for all six logged reading choices, sometimes with AI ratings visible. [Usage](usage_log.md) |
| Add an LLM | **Chat** made citation counts easy to ask for. I trusted Explore more when narrowing what to read. **The agent** drafted summaries, ratings and source evidence for review. I logged one assessment session and lack a comparison of its effect on reading choices. [Usage](usage_log.md) · [Peer test](user_test.md) · [Agent traces](agent_traces.md) |

## 4. Measured results

| Metric | Milestone 5 | Milestone 6 Part E |
| --- | ---: | ---: |
| Golden-question score | 5.5/15 (36.7%) | 5/15 (33.3%) |
| Correct declines on Q13–Q15 | 1/3 | 1/3 |
| Chat median / maximum time | 8.383 / 9.927 s | 9.693 / 12.705 s |
| Average trace cost per question | $0.001054 | $0.001069 |
| Agent success | — | 4/5 runs, batches 3–7 |
| Agent median / maximum time | — | 3.098 / 9.380 s |
| Average trace cost per agent run | — | About $0.00076 |

Grading changes on Q07 and Q13 explain the half-point drop. The same-input agent decline passed twice. Two different article pairs had mixed results. I aimed to use the site in four of six planned sessions and get four chatbot wins in five questions paired with SQL. I logged six reading choices. The planned-session count and paired SQL results are unverified. Joshua Weaver picked a paper in 1:30, got the citation answer and media-attention decline in 1:40, and approved one assessment in 4:00 after I rephrased the task. [M5](eval_m5.md) · [M6](eval_report.md#milestone-comparison) · [Targets](implementation_brief.md#3-value-hypothesis) · [Peer test](user_test.md)

## 5. Measured cost

| Four-week API projection | One pilot user / project | 100 similar users |
| --- | ---: | ---: |
| At logged use | About $0.0074 | About $0.74 |
| At December’s testing-inclusive pace | About $0.31 | About $30.80 |

For logged use I assumed one question per chat-assisted entry and one batch for the agent entry over November 25–December 5. I left some testing out of the usage log. The Spend page shows $0.11 for December through December 10 and $0.07 for December 4–10 alone. I projected both usage scenarios to four weeks. Scaling to 100 assumes similar volume and rates per user. [Usage](usage_log.md) · [Unit costs](eval_report.md#milestone-comparison) · [OpenAI API Spend dashboard](https://platform.openai.com/usage)

I budgeted $2/month for the API with a $5 cap. Even the testing-inclusive projection is below that budget. At 24 questions the early estimate was $0.0252 and the M6 rate gives about $0.026. Per-question cost was close to my estimate, and I used chat less often than planned. Render is configured at $0 on its free plan. The brief assumes free tiers for the other services and records $20/month for ChatGPT Plus for development. App API use is metered. I logged 10 minutes for one assessment session. Total build, upkeep and review time are unmeasured. [Cost estimate](implementation_brief.md#4-early-cost-estimate) · [Hosting](../render.yaml) · [Usage](usage_log.md)

## 6. Risks and monitoring

Visitors can browse public cards and favorites. Chat uses fixed read-only queries for authorized users. I start batches and approve or reject the agent’s pending drafts. Notebook edits and confirmed removals are owner actions. The database blocked writer approval and deletion. Red-team retests stopped an irrelevant source and a repeated lookup. At scale, readers could waste time, repeat unsupported research claims or have private notes exposed. [Permissions](implementation_brief.md#part-a-permissions-matrix) · [Red-team tests](red_team.md)

| Proposed production alert | Threshold | Who gets alerted |
| --- | --- | --- |
| Private-note exposure or unauthorized write | Any confirmed event | Site maintainer, who pauses access |
| Freshness | More than four days since last successful check, or unknown | Sync maintainer |
| Grounding or relevance | Any unsupported claim or irrelevant proposal in weekly review | Library owner |
| Combined API spend | $2 in a month alerts, $5 pauses model calls | Billing owner |

## 7. Adoption plan

I’d start with classmates and colleagues who already look for AI research. Joshua said he’d use it to stay current and wanted sensitive notes kept private. He took almost a minute to find chat, was unsure what the rating meant and got stuck at Pending Assessment. I’d label the score as relevance to my interests, keep source links visible and make the queue’s next step obvious. I’d pilot Explore first and check that people can choose a paper and explain the score without help. [Peer test](user_test.md)

## 8. My measured verdict

| Logged activity | Before → after uses | Median time | Median confidence |
| --- | ---: | ---: | ---: |
| Reading or watching decisions | 4 → 6 | 6 → 1 min | 1.5 → 2.5/5 |
| All complete entries | 8 → 8 | 4 → 1 min | 2 → 3/5 |

I chose faster and felt more confident in this small comparison. I picked up a paper on cognitive offloading and saved another as a favorite. I also lost 10 minutes on a rated paper that turned out to have nothing to do with AI. I can say what I chose through the site. I can’t tell what I’d have chosen on those same days without it. I’ll keep using Explore and the notebook after class because I can find something to read and come back to my notes. [Baseline](baseline_log.md) · [Usage](usage_log.md)

## 9. Final scorecard

| Factor | 4.3 | 7.3 | Final | Evidence |
| --- | --- | --- | --- | --- |
| Real user and workflow | Green | Green | Green | Six reading choices logged. |
| Data access | Yellow | Yellow | Yellow | OpenAlex works. Other source coverage is limited. |
| Data understanding | Yellow | Yellow | Yellow | Joshua was unsure what the score meant. |
| Freshness and monitoring | Yellow | Green | Green | Live sync trace and stale-data warning. |
| Grounding | Yellow | Yellow | Red | Chat still claimed unread status without reading data. |
| Bounded autonomy | Yellow | Green | Green | Database denied writer approval and deletion. |
| Evaluation | Yellow | Green | Green | Two graded chat runs and scored agent tasks. |
| Measured value and cost | Yellow | Yellow | Yellow | Time and spend measured. Added AI value unclear. |
| Adoption | Red | Yellow | Yellow | Repeat owner use. One first-time peer needed help. |
| Governance and accountability | Red | Yellow | Yellow | Owner review tested. Note recovery unverified. |

Grounding changed my judgment most because I could only spot the unread claim by knowing what the tool actually returned. [Prior ratings](implementation_brief.md#part-d-implementation-scorecard-v2) · [Evaluation](eval_report.md) · [Peer test](user_test.md)

## 10. Recommendation

Keep piloting the library and keep assessment drafts under owner review. Before giving chat to more people, require the reading-status check and fixed decline, rerun the golden questions and complete the five-question SQL comparison. Before offering private notebooks to others, test account isolation and note recovery. If chat misses the four-win target, I’d keep Explore as the way to choose a paper. [Planned checks](eval_report.md#73-follow-up--reading-activity-regression-checks) · [Value hypothesis](implementation_brief.md#3-value-hypothesis)
