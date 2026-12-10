# Final business case | AI Research Discovery

## 1. Executive summary

About twice a week, I look for AI research worth my time, and I used to search YouTube, LinkedIn, Google and OpenAlex with little confidence in what I found. I built a library where I can filter papers, keep private notes, ask questions and review assessments drafted by an agent. My median reading decision fell from 6 minutes to 1 minute in my logs, and the chatbot scored 5/15 on the final evaluation. My December API spend through December 10 was $0.11, including testing and my classmate’s session. I’d keep piloting Explore, review the agent’s assessments myself and wait for better evidence before expanding access to chat. [Decision logs](#8-my-measured-verdict) · [Evaluation](eval_report.md) · [API spend](#5-measured-cost)

## 2. Problem and workflow

I started out looking for better AI news. As I worked on the library, I realized I also wanted to go straight to the research and keep track of ideas I might come back to. I now start with Recent Publications or narrow the collection in Explore. When something looks promising, I open the source to judge it for myself and save my progress or notes as I read. [Implementation Brief](implementation_brief.md#1-workflow-and-baseline) · [Usage log](usage_log.md)

## 3. Should this use AI?

I could keep using search and feeds, with my notes scattered across tools. In my baseline I spent 30 minutes on OpenAlex choosing one paper. The database gives me a collection I can filter and a reading history I can return to. I used those data views for all six logged reading choices, sometimes with an AI rating on the card. [Baseline](baseline_log.md) · [Usage](usage_log.md)

Chat made it easy to ask for citation counts, and I felt more confident in Explore when narrowing down what to read. The agent gave me a draft summary, a relevance rating and a source passage I could check. I logged one assessment session and still don’t know whether the draft helps me choose a better paper. [Usage](usage_log.md) · [Peer test](user_test.md) · [Agent traces](agent_traces.md)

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

The half-point drop came from grading changes on Q07 and Q13. The agent passed both repeats of the same decline task, with mixed results when asked to assess two different pairs of papers. [M5](eval_m5.md) · [M6](eval_report.md#milestone-comparison)

I wanted to use the site in four of six planned sessions and see chat beat SQL on four of five questions. My log shows six reading choices, although it tracks individual uses and leaves the planned-session count open. I still need to run the paired comparison. [Targets](implementation_brief.md#3-value-hypothesis) · [Usage](usage_log.md)

Joshua Weaver picked a paper in 1:30. In 1:40 he found the most-cited paper in chat and saw that it couldn’t answer the media-attention question. He approved one assessment in 4:00 after I rephrased the task. [Peer test](user_test.md)

## 5. Measured cost

The project spent **$0.11 in December through December 10**, including my testing and one classmate’s session. The dashboard shows $0.07 for December 4–10 alone. I used the system several times a day during testing, and some of that activity is outside my usage log. I expect to spend less over the rest of December as I go back to about two research sessions a week. [OpenAI API Spend dashboard](https://platform.openai.com/usage) · [Usage](usage_log.md)

To estimate cost at my logged pace, I assumed one question per chat-assisted entry and one batch for the assessment entry between November 25 and December 5. At the recorded unit costs, that pace would cost about **$0.0074 per four weeks for me** or **$0.74 for 100 similar users** with the same activity and rates per person. [Usage](usage_log.md) · [Unit costs](eval_report.md#milestone-comparison)

In my brief I budgeted $2/month for the API with a $5 cap. I estimated $0.0252 for 24 questions, which would cost about $0.026 at the M6 rate. My December spend to date is below budget. Chat questions cost about what I expected, and I used chat less often than planned. [Cost estimate](implementation_brief.md#4-early-cost-estimate) · [Usage](usage_log.md)

Render is configured at $0 on its free plan, and my brief assumes free tiers for the other services. I used my $20/month ChatGPT Plus subscription for development. The app’s API charges depend on usage. I logged 10 minutes for one assessment session and have no total for building, maintaining or reviewing the system. [Cost estimate](implementation_brief.md#4-early-cost-estimate) · [Hosting](../render.yaml) · [Usage](usage_log.md)

## 6. Risks and monitoring

Visitors can browse public cards and favorites, and authorized users can ask questions through chat’s fixed read-only queries. I start assessment batches, decide which drafts to approve and control notebook edits and confirmed article removals. The database blocked the agent from approving drafts and deleting articles. Retests also showed that the system stopped an irrelevant source and a repeated lookup. With more readers, a poor recommendation could waste their time, an unsupported claim could be repeated, and a leak could expose their private notes. [Permissions](implementation_brief.md#part-a-permissions-matrix) · [Red-team tests](red_team.md)

| Proposed production alert | Threshold | Who gets alerted |
| --- | --- | --- |
| Private-note exposure or unauthorized write | Any confirmed event | Site maintainer, who pauses access |
| Freshness | More than four days since last successful check, or unknown | Sync maintainer |
| Grounding or relevance | Any unsupported claim or irrelevant proposal in weekly review | Library owner |
| Combined API spend | Alert at $2 in a month. Pause model calls at $5. | Billing owner |

## 7. Adoption plan

I’d start with classmates and colleagues who already look for AI research. Joshua said he’d use the library to stay current and wanted sensitive notes kept private. He took almost a minute to find chat, was unsure what the rating meant and got stuck at Pending Assessment. For the Explore pilot, I’d keep source links visible, label the rating as relevance to my interests and watch whether someone new can choose a paper and explain the score without help. I’d also make the next step in the assessment queue clearer. [Peer test](user_test.md)

## 8. My measured verdict

| Logged activity | Before → after uses | Median time | Median confidence |
| --- | ---: | ---: | ---: |
| Reading or watching decisions | 4 → 6 | 6 → 1 min | 1.5 → 2.5/5 |
| All complete entries | 8 → 8 | 4 → 1 min | 2 → 3/5 |

In this small comparison I chose faster and felt more confident. I found a paper on cognitive offloading and saved another as a favorite. I also spent 10 minutes on a rated paper that turned out to have nothing to do with AI. The log shows what I chose through the site and leaves open what I would have picked on those days without it. I’ll keep using Explore and the notebook after class because I can find something to read and come back to what I thought about it. [Baseline](baseline_log.md) · [Usage](usage_log.md)

## 9. Final scorecard

| Factor | 4.3 | 7.3 | Final | Evidence |
| --- | --- | --- | --- | --- |
| Real user and workflow | Green | Green | Green | I logged six reading choices. |
| Data access | Yellow | Yellow | Yellow | OpenAlex works, and other source coverage is limited. |
| Data understanding | Yellow | Yellow | Yellow | Joshua was unsure what the score meant. |
| Freshness and monitoring | Yellow | Green | Green | A live trace records the last successful check, and chat warns when the library is stale. |
| Grounding | Yellow | Yellow | Yellow | Chat cites the records it looks up. Its unread claim exceeded those records, and the reading-activity retest is pending. |
| Bounded autonomy | Yellow | Green | Green | Database denied writer approval and deletion. |
| Evaluation | Yellow | Green | Green | I graded two chat runs, and the M6 report scores the agent tasks. |
| Measured value and cost | Yellow | Yellow | Yellow | I measured time and spend. I’m still unsure whether chat or the agent improved my choices. |
| Adoption | Red | Yellow | Yellow | I used the library repeatedly. Joshua needed help with the agent task. |
| Governance and accountability | Red | Yellow | Yellow | I tested owner review and still need to verify note recovery. |

I rate grounding Yellow for this pilot because I can trace an answer back to the records, but I still need to check whether those records support the claim. Bounded autonomy is the biggest improvement since my brief because the database now enforces my role as the person who decides what gets published. [Prior ratings](implementation_brief.md#part-d-implementation-scorecard-v2) · [Evaluation](eval_report.md) · [Peer test](user_test.md)

## 10. Recommendation

I’d keep the library in a small pilot centered on Explore. It already helps me find papers I want to read, and I can keep reviewing the agent’s drafts myself while I learn whether they improve those choices.

I’d consider giving more people access to chat once it can verify reading activity and explain when that data is unavailable. I’d rerun the golden questions and compare chat with SQL on the five questions from my brief. If chat falls short of four wins, I’d stick with Explore for reading decisions. Before offering private notebooks to other readers, I’d test that accounts are isolated and notes can be recovered. [Planned checks](eval_report.md#73-follow-up--reading-activity-regression-checks) · [Value hypothesis](implementation_brief.md#3-value-hypothesis)
