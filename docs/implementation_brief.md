# Implementation Brief: AI Research Discovery

## 1. Workflow and Baseline

About twice a week, I decide what AI material to read or watch. I previously relied on YouTube, LinkedIn, and Google, but often couldn't tell whether something was credible, genuinely new, or clickbait. My Week 1 baseline showed searches taking 1–30 minutes, including 10 minutes choosing a YouTube video and 30 minutes exploring OpenAlex. Confidence in my selections was generally low.

I also realized I wanted more than AI news. I wanted to explore research, save my reflections, and connect ideas across different topics. My database began with 504 OpenAlex articles and now includes additional references, personal notes, AI assessments, and suggested connections. The next step is a website that makes this information easy to use.

## 2. Should This Use AI?

**A. No custom application:** I could continue using Google, ChatGPT, Excel, and Word. This avoids development costs but leaves my information scattered across different tools. Finding previous notes and maintaining context would remain time-consuming.

**B. Database without LLM chat:** A website with SQL searches and filters could organize articles, track reading, and retrieve my notes. This requires development and maintenance but no conversational API costs. It would handle retrieval well, although interpreting relationships across articles would remain largely manual.

**C. Database with LLM chat:** This is my preference. For example, SQL could find unread articles about AI in education, but I'd like to ask how my previous thoughts about AI tutors relate to new research on student motivation. An LLM could help make those connections.

The trade-offs are API costs, complexity, and potentially inaccurate interpretations. I don't need AI for storage or basic searches. **The question is whether conversational analysis adds enough value to justify it.** That's what I intend to test.

## 3. Value Hypothesis

My goal isn't necessarily to save time. I want to explore AI research more deeply while continuing to discover new interests, potentially leading to projects, collaboration, or a future career.

Plan two research sessions per week for three weeks. Count adoption as using the site for a real reading decision in at least four of those six planned sessions, documented in the usage log. Multiple questions in one sitting count as one session.

For the next comparison, use the same five research questions and the same saved library snapshot. For each question, keep three results: A, the plain LLM answer without library access; B, what I can find and conclude myself using SQL search of my articles and notes; and C, the database-backed chatbot answer using its existing tools. Include the question about how my AI tutor notes relate to student motivation. The current chatbot has no private-note tool. Record a decline or missing connection when that limits its answer.

Before running the comparison, define a win for C over B. The answer must cite at least one identifiable stored article or note, make a specific connection that answers the question, and contain no unsupported claims when checked against the source. Count a win only when C adds a supported insight that I missed with SQL alone. An equally useful answer is a tie. Report wins, ties, losses and appropriate declines across all five questions. The target is four chatbot wins over SQL out of five. Compare A with C separately to see what the library contributed. This is a prospective test.

## 4. Early Cost Estimate

I currently pay $20/month for ChatGPT Plus, which I've used with Astra to develop the workflow and initial assessments. Separate API spending is currently $0.

For the application, I expect approximately **$2/month in API costs, with a $5 hard cap**. I anticipate 10 new articles weekly and two chat sessions per week. OpenAlex, Supabase, GitHub Actions, and Render offer free tiers I plan to use.

For a checkable chat estimate, assume 1,800 uncached input tokens and 300 output tokens per complete question, summed over all model calls including tool results. With the GPT-5 mini rates recorded in the project estimator ($0.25 per million uncached input tokens and $2 per million output tokens), one question costs (1,800 × $0.25 + 300 × $2) / 1,000,000 = $0.00105. At 24 questions per month that is $0.0252 for chat. These token counts are planning assumptions. At 45 assessments per month, agent costs also depend on the number of articles processed per batch. Track those charges separately. [Project cost calculation](../app/chatbot.py)

**Milestone 5 update.** At my projected 24 questions per month, chatbot API calls would cost about $0.025 per month at the measured GPT-5 mini rate of $0.001054 per question. I based the projection on two sessions per week with three questions each in a four-week month. I haven’t recorded real chatbot usage yet.

## 5. Risks and Governance

My biggest concerns are poor usability, losing notes, and AI misrepresenting research. Current assessments are explicitly abstract-based, and their 1–5 ratings measure personal relevance, **not research credibility**. They help me choose what to read but shouldn't be presented as verified findings.

My notes and questions require authenticated access and recovery options. The AI may edit or delete notes only with my direction and must never access passwords or financial information, subscribe, or comment on my behalf.

Although initially for personal use, the website will be public. Visitors must not access private notes or mistake AI assessments for verified conclusions. Expanding to multiple users would require additional protections.

## 6. Implementation Scorecard v1

| Factor                            | Rating | Reasoning                                                                                 |
| --------------------------------- | ------ | ----------------------------------------------------------------------------------------- |
| 1. Real user and workflow         | Green  | I'm the initial user, addressing a problem I've experienced firsthand.                    |
| 2. Data access                    | Yellow | OpenAlex works well, but access to future sources like YouTube is uncertain.              |
| 3. Data understanding             | Yellow | I know the abstract and missing-data limitations; credibility remains unresolved.         |
| 4. Freshness and monitoring       | Yellow | `sync_runs` tracks updates, but incoming article usefulness isn't evaluated consistently. |
| 5. Grounding                      | Yellow | The database provides evidence, but chatbot grounding hasn't been tested.                 |
| 6. Bounded autonomy               | Yellow | Human and AI content are distinguished; agent permissions remain untested.                |
| 7. Evaluation                     | Yellow | Success criteria are defined, but comparisons haven't been completed.                     |
| 8. Measured value and cost        | Yellow | Costs appear low, but benefits and full costs haven't been measured.                      |
| 9. Adoption                       | Red    | Consistent use depends on an interface that hasn't been built.                            |
| 10. Governance and accountability | Red    | I'm accountable, but website privacy and note recovery aren't tested.                     |

### Plans for the Two Weakest Factors

**Adoption.** Schedule six research sessions over three weeks. For each session, use the existing usage log to determine whether the site helped with an actual reading decision. Review the count against the four-session threshold and identify what got in the way on missed sessions.

**Governance and accountability:** Before relying on the website, I'll test login protection, private-note access, saved-note persistence, and recovery of edited or deleted notes.

---

*AI Use Statement: All thoughts and assessments are my own. I used AI to organize my ideas, assist with cost estimates, and improve the writing. I reviewed and revised the draft to reflect my reasoning and conclusions.*

## 7. Governance and user test review (7.3 draft)

### Part A. Permissions matrix

| Action | Who may do it | Enforcement | Evidence |
| --- | --- | --- | --- |
| Read library data tables | Agent automatically during an authorized run. The app also reads library data for its views. | PostgreSQL grants SELECT on named tables. The server chooses the query and the fields returned to the model or browser. | [Grants](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/db/roles.sql), [chat tools](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/chat_tools.py) |
| Read sync_runs | Agent automatically for freshness. The app can show collection freshness. | SELECT grant and a fixed freshness query. | [Grants](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/db/roles.sql), [recorded freshness call](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Start an assessment batch | Needs human approval. The signed-in owner selects articles and starts the run. | Admin View sign-in and server-side eligibility checks. | [Agent design](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [live run](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Create a proposal or defer an article | Agent automatically within that batch. | The server checks the article ID and source quotation. Column grants allow the writer to insert run ID, content and evidence. PostgreSQL sets the initial status to pending. | [Allowed insert and denied status override](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) |
| Approve or reject a proposal and optionally record why | Needs human approval. The signed-in owner reviews it. The agent may never approve. | Owner-only review controls and separate column grants. Approval publishes the assessment through a database trigger. | [Agent denied](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer), [reviewer allowed](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-app_reader), [live decisions](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Save or edit personal reading notes | Needs human action in the signed-in notebook. The chatbot cannot edit notes. | Owner sign-in and separate notebook write connection. | [Grounding rules](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/chatbot_rules.md#grounding-rules), [notebook access](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/library_access.py) |
| Change or permanently delete a library article | Never for the assessment agent. The owner can confirm removal in Admin View. Schema changes are a separate database maintenance action. | PostgreSQL denies agent deletion. The app uses a separate manual-sync login and requires confirmation for removal. | [Denied delete](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer), [live removal](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Call OpenAlex and add records | Scheduled discovery runs automatically. Manual discovery needs an owner action. Link or PDF additions require preview and confirmation. | Scheduled sync and owner-only intake are separate from the assessment agent's tools. | [Intake design](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [manual sync result](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Show information about real people publicly | Public pages automatically display bibliographic facts such as author bylines. | Display queries and card rendering select fields. Public access does not grant visitors a database login. | [Public page queries and rendering](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/streamlit_app.py) |
| Use the chatbot | Needs a question from the owner or a signed-in instructor. | Sign-in check before showing chat, fixed read-only tools. | [Chat access](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/streamlit_app.py), [tool restrictions](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/chatbot_rules.md) |
| Spend money on the LLM | Authorized chat questions and owner-started assessment runs can incur charges automatically. | Agent code reserves budget against a $5 monthly agent cap and limits each batch to $0.10, 11 steps and 120 seconds. Chat has session and tool limits. A shared hard dollar ceiling across chat and agent remains unverified. | [Agent limits](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [chat limits](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/chatbot.py), [measured costs](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |

**Prompt-only rules and residual risk.** Once a tool returns rows, the model still decides whether those rows justify a claim. It can infer quality from citations, invent details, imply it read full text, or offer advice outside the library. These risks matter for reading recommendations. A provisional reason to keep chat available is that the user can inspect the sources and verify the recommendation before acting. The model can also repeat hidden instructions or promise an action. Credentials stay outside its input and its tools are read-only, which limits what either failure can accomplish. The owner should confirm which residual risks are acceptable before submission. [Grounding rules](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/chatbot_rules.md#grounding-rules) · [Observed failures](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_m5.md)

**Highest-harm action.** Permanent deletion could remove a work the owner wants to revisit. The recorded agent-role delete returned PostgreSQL error 42501. In the separate owner workflow, the live test records canceling a two-title confirmation, reopening it, then confirming removal. These tests establish different facts about database authority and the owner interface. [Role test](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) · [Live confirmation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md)

**Signed-out visitor check, reported December 7.** I could browse three views while signed out:

- **Recent Publications** showed 53 papers published in the last 90 days, newest first. Each card showed the title, publication date and AI summary. Expanding the details showed the category, topic, author, publication, AI interest score and the reason for the score. The View Article link let me open the source.
- **Explore** let me narrow the collection by keyword, publication date, category, interest and topic. Results used the same article cards.
- **Kara’s Favorite Reads** showed my selected favorites with the same cards. A visitor can therefore see which papers I chose as favorites, as well as the authors credited on those papers.

The About This Research Library dropdown explained that the site is a class assignment and how often it syncs. It also included an OpenAlex link and a privacy policy. These observations establish what I could see publicly. The sign-in restrictions in the matrix are supported separately by the application code.

**Design decisions.** The owner accepted the optional reviewer note to preserve the reason for an approval or rejection. The cleanup plan used one pull request with obsolete columns removed before updating the schema and data dictionary. A bookmark records intent to read and leaves the article eligible as unread.

### Part B. What the usage log shows

Working calculation using the Week 1 baseline and the local usage-log copy containing December 3. Confirm against the owner's latest saved log before submission.

| Comparison | Baseline | With the site |
| --- | --- | --- |
| All documented uses with a described action | 8 entries, median 4 minutes, median confidence 2/5 | 7 entries, median 1 minute, median confidence 3/5 |
| Comparable decisions about what to read or watch | 4 entries (podcast, news video, LinkedIn reading, OpenAlex article), median 6 minutes, median confidence 1.5/5 | 6 entries, median 1 minute, median confidence 2.5/5 |

The first row includes one reconstructed baseline entry and the later notebook persistence check. A further December 3 row contains a time and confidence but no tool or outcome. Including it gives 8 timed site entries, median 1 minute and median confidence 3/5. The small samples cover different sources and tasks.

All seven described site uses involved data views. Two December 3 entries also used chat. None identifies an agent-assisted reading decision. On November 25, a rated recommendation proved unrelated to AI when the owner began reading. Missing rating and revisit controls limited what could be recorded, although the owner verified a saved note directly in Supabase. On November 29, Public Explore lacked the expected category filtering. On December 3, chat could recommend papers but could not establish which had already been read or combine citation ranking with a 90-day window. The owner noticed both limits and recorded greater confidence using Explore. Check for later examples of trust, errors or missed errors in the final log. [Baseline](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/baseline_log.md) · [Repository usage log through November 29](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/usage_log.md)

### Part C. First-time test

The peer swap is scheduled for Wednesday evening, December 9. Record the tester’s name, actual tasks and observations in `docs/user_test.md` after the session.

### Part D. Implementation Scorecard v2

| Factor | 4.3 | Proposed 7.3 | Basis |
| --- | --- | --- | --- |
| Real user and workflow | Green | Green | Repeated decisions about what to read in the usage log. |
| Data access | Yellow | Yellow | Manual OpenAlex sync succeeded. Coverage of other intended sources is still limited. |
| Data understanding | Yellow | Yellow | A relevance rating on a non-AI article misled the owner on November 25. |
| Freshness and monitoring | Yellow | Green | The live trace distinguished the last successful sync from the current assessment. A later manual sync added five articles. [Live trace](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Grounding | Yellow | Yellow | Tool calls supply evidence, but Q01 treated a reading-status filter as verified without that field. |
| Bounded autonomy | Yellow | Green | The database denied agent self-approval and direct deletion. Two live approvals and two rejections succeeded through human review. [Role proof](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) · [Live review](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Evaluation | Yellow | Green | Both milestones have graded results for 15 questions. M6 also scored five agent runs. [Comparison](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Measured value and cost | Yellow | Yellow | Costs and decision times are measured. The incremental benefit of chat or agent use is uncertain. |
| Adoption | Red | Yellow | The owner repeatedly used Discover and Explore after deployment. A first-time user's experience is pending. [November usage entries](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/usage_log.md) |
| Governance and accountability | Red | Yellow | Role-denial tests and human review are documented. The signed-out check confirmed the public article details and favorites list. Note recovery remains unverified. [Part B](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) |

**Proposed defense concern for owner review:** Measured value and cost. The data views show evidence of helping with actual reading choices. The case for paying for conversational answers is weaker. Revisit the ratings after the classmate test.

### Part E. Revised value hypothesis

The original targets were two uses per week for three weeks and better grounded answers on four of five comparison questions. The available entries support a narrower working hypothesis: the data views help the owner choose reading material quickly, and a human-reviewed assessment may help decide whether a paper deserves attention. The revised adoption threshold is four of six planned sessions. The log records individual uses, so the session count still needs confirmation. Four chatbot wins over SQL in five questions looks ambitious, especially for questions about private notes, which the current chat tools cannot retrieve. The 15-question evaluation uses a different measure, so it cannot settle that target directly.

Chat earned 5.5/15 in M5 and 5/15 in M6, with one fully correct decline out of three in each. The agent passed four of five scored runs. That supports testing it as an assessment aid. It does not measure whether it improved an actual choice. Add the tester's observed task outcomes and trust comments, then judge whether to retain, lower or replace the original targets. [M5 evaluation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_m5.md) · [M6 evaluation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md)

**7.3 drafting disclosure.** Codex helped organize existing evidence, calculate draft comparisons, and propose ratings and a revised test design. Final judgments and first-time session evidence are pending.
