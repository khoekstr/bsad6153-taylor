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

## 7. Governance and user test review (7.3)

### Part A. Permissions matrix

| Action | Who may do it | Enforcement | Evidence |
| --- | --- | --- | --- |
| Read library data tables | **Agent automatically**. The article assessment workflow reads article inventory and source material as `agent_writer`. Chatbot tools query as `app_reader`. Public library views read as `library_web_reader`. | **database grant / code.** PostgreSQL grants SELECT on named tables. The server chooses the query and the fields returned to the model or browser. | [Grants](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/db/roles.sql), [chat tools](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/chat_tools.py) |
| Read sync_runs | **Agent automatically**. At the start of a batch, the article assessment workflow checks when the library last synced. It shares the chatbot’s `get_data_freshness` lookup, which reads `sync_runs` as `app_reader`. | **database grant / code.** SELECT grant and a fixed freshness query. | [Grants](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/db/roles.sql), [recorded freshness call](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Start an assessment batch | **Needs human approval**. I sign in as the owner, select articles, and start the batch in Admin View. | **sign-in / code.** Admin View sign-in and server-side eligibility checks. | [Agent design](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [live run](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Save a pending proposal during a batch I started | **Agent automatically**. After I select the articles and click **Start AI Assessment**, the workflow saves each validated proposal as `agent_writer` for my review. | **database grant / code.** The server checks the article ID and source quotation. Column grants allow the writer to insert run ID, content and evidence. PostgreSQL sets the initial status to pending. | [Allowed insert and denied status override](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) |
| Approve or reject a proposal and optionally record why | **Needs human approval**. I accept or reject the proposal in Admin View. The app records my decision as `app_reader`. The `agent_writer` role cannot approve it. | **database grant / code / sign-in.** Owner-only review controls and separate column grants. Approval publishes the assessment through a database trigger. | [Agent denied](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer), [reviewer allowed](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-app_reader), [live decisions](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Save or edit personal reading notes | **Needs human approval**. I save or edit my notes in the signed-in notebook using the `library_notebook` connection. | **database grant / code / sign-in.** Owner sign-in and the separate `library_notebook` connection. | [Grounding rules](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/chatbot_rules.md#grounding-rules), [notebook access](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/library_access.py) |
| Change or delete a library article as `agent_writer` | **Never**. The assessment workflow’s `agent_writer` role has no grant to update or delete an article. | **database grant.** PostgreSQL denies the write. | [Denied delete](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer), [live removal](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Permanently remove an article before assessment | **Needs human approval**. In Admin View, I select it under **Articles Pending Assessment**, click **Remove Article**, and confirm **Permanently remove**. Admin View uses the `manual_sync` connection. | **database grant / code / sign-in.** The owner-only removal action requires confirmation and uses a separate database login. | [Denied delete](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer), [live removal](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Call OpenAlex and add records on schedule | **Agent automatically**. The scheduled discovery job calls OpenAlex and imports eligible articles. | **code.** The scheduled job runs the discovery process. | [Intake design](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [manual sync result](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Start manual OpenAlex discovery or confirm a link or PDF addition | **Needs human approval**. I start manual discovery in Admin View. For a link or PDF, I preview the source and confirm the addition. | **code / sign-in.** Intake controls are available to the signed-in owner. | [Intake design](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [manual sync result](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Show the author byline on a public article card | **Agent automatically**. When a visitor expands the card details, the site shows who wrote the paper and where it was published. | **code.** The site reads the author and publication fields using `library_web_reader`. | [Public page queries and rendering](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/streamlit_app.py) |
| Use the chatbot | **Needs human approval**. A signed-in instructor or I can submit a question. The chatbot’s database lookups run as `app_reader`. | **database grant / code / sign-in.** Sign-in check before showing chat. Fixed queries run as `app_reader` in a read-only transaction. | [Chat access](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/streamlit_app.py), [tool restrictions](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/chatbot_rules.md) |
| Spend money on the LLM | **Agent automatically**. The app can make paid model calls when I start an assessment batch or when a signed-in instructor or I submit a chat question. | **code / sign-in.** Agent code reserves budget against a $5 monthly agent cap and limits each batch to $0.10, 11 steps and 120 seconds. Chat has session and tool limits. A shared hard dollar ceiling across chat and agent remains unverified. | [Agent limits](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md), [chat limits](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/app/chatbot.py), [measured costs](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Draw a research conclusion from retrieved records | **Agent automatically**. The chatbot interprets records in response to a question from me or a signed-in instructor. It should decline if those records cannot support the conclusion. | prompt only | [Chatbot grounding rules](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/chatbot_rules.md#grounding-rules), [Q01 evaluation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_m5.md#three-instructive-failures) |

**Prompt-only rule and residual risk.** In Q01, the chatbot called papers unread even though its lookup returned no reading status. I plan to enforce known reading-status requests in code. When I ask for papers I haven’t recorded reading, the app will require a query that checks active reading activity. A bookmark alone will leave the article eligible. If the query is unavailable, the app will return a fixed decline. I’ll keep the current enforcement marked **prompt only** until the change is implemented and tested.

I’m willing to accept some uncertainty when the chatbot suggests how two retrieved papers relate. I’ll use those connections as leads for deciding what to read and check the cited papers before relying on them. [Draft chatbot rules](chatbot_rules.md#reading-activity-for-chatbot-recommendations-73-draft) · [Pending regression checks](eval_report.md#73-follow-up--reading-activity-regression-checks)

**Highest-harm action.** Permanent deletion could remove a work the owner wants to revisit. The recorded agent-role delete returned PostgreSQL error 42501. In the separate owner workflow, the live test records canceling a two-title confirmation, reopening it, then confirming removal. These tests establish different facts about database authority and the owner interface. [Role test](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) · [Live confirmation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md)

**Signed-out visitor check, reported December 7.** I could browse three views while signed out:

- **Recent Publications** showed 53 papers published in the last 90 days, newest first. Each card showed the title, publication date and AI summary. Expanding the details showed the category, topic, author, publication, AI interest score and the reason for the score. The View Article link let me open the source.
- **Explore** let me narrow the collection by keyword, publication date, category, interest and topic. Results used the same article cards.
- **Kara’s Favorite Reads** showed my selected favorites with the same cards. A visitor can therefore see which papers I chose as favorites, as well as the authors credited on those papers.

The About This Research Library dropdown explained that the site is a class assignment and how often it syncs. It also included an OpenAlex link and a privacy policy. These observations establish what I could see publicly. The sign-in restrictions in the matrix are supported separately by the application code.

**Design decisions.** I accepted the optional reviewer note to preserve the reason for an approval or rejection. The cleanup plan used one pull request with obsolete columns removed before updating the schema and data dictionary. A bookmark records intent to read and leaves the article eligible as unread.

### Part B. What the usage log shows

| What I counted | Baseline uses | Site uses | Median time, before → after | Median confidence, before → after |
| --- | ---: | ---: | --- | --- |
| Decisions about what to read or watch | 4 | 6 | 6 min → 1 min | 1.5/5 → 2.5/5 |
| All entries with a described task, time and confidence | 8 | 8 | 4 min → 1 min | 2/5 → 3/5 |

For the reading comparison, my baseline choices were a podcast, a news video, something to read on LinkedIn, and an OpenAlex article. The broader baseline also includes choosing a tool, checking an assignment, focusing my project and evaluating a newsletter as a source. One baseline entry was reconstructed. My eight site entries include six reading choices, a notebook check and an article assessment. I excluded the unfinished December 7 row. These are small samples of different decisions.

**Where I got value.** I used Discover (later Recent Publications) or Explore for all six reading choices. On November 25, Discover helped me find an article on AI cognitive offloading in one minute. On November 27, I used Explore to find a paper, skim it, mark it partially read and save it as a favorite. Two of the six choices also used chat, so their times do not isolate a chatbot benefit. The views have the clearest evidence of helping me choose. On December 5, I spent ten minutes assessing articles in Admin View and recorded confidence of 4/5.

| When | What I noticed or questioned | How I checked or responded |
| --- | --- | --- |
| Nov 25 | I spent ten minutes on a rated recommendation that turned out to have nothing to do with AI. | I caught the mismatch when I started reading. I recorded confidence of 1/5. |
| Nov 25 | I wanted to record why I liked an article, rate it or flag it to revisit. Those controls were missing. I also wanted to know whether my notes actually saved. | I checked Supabase and found my saved note. I could record reading progress, and I documented the missing features. |
| Nov 29 | Public Explore showed topics too broadly and lacked the category filter I expected from the signed-in view.(PeerFeedback)     | I noticed the difference while using the public site. I found an article in one minute but recorded confidence of 1/5. |
| Dec 3 | Chat could recommend papers but could not tell which ones I had already read. In a second use, it could rank papers by citations but could not restrict that ranking to the last 90 days. | I recognized both limits and wrote that I felt more confident using Explore. |
| Dec 5 | New assessments seemed to cluster at 4/5. I questioned whether the ratings would vary across runs and how useful they were without learning from my notes and ratings. | I recorded my doubts. I did not identify a specific incorrect assessment or record a repeat test that established the ratings were unstable. |

Sources for this comparison are my [Milestone 1 baseline](baseline_log.md) and the completed entries through December 5 in my [usage log](usage_log.md).

### Part C. First-time test

Joshua Weaver tested my site on December 9. He chose a paper in 1 minute 30 seconds, completed the chatbot task in 1 minute 40 seconds, and approved a proposed assessment in 4 minutes. For the third task, I helped him select the owner login and rephrased the instruction after two minutes. [My first-time test notes](user_test.md)

### Part D. Implementation Scorecard v2

| Factor | 4.3 |  7.3 | Basis |
| --- | --- | --- | --- |
| Real user and workflow | Green | Green | Repeated decisions about what to read in the usage log. |
| Data access | Yellow | Yellow | Manual OpenAlex sync succeeded. Coverage of other intended sources is still limited. |
| Data understanding | Yellow | Yellow | A relevance rating on a non-AI article misled the owner on November 25. |
| Freshness and monitoring | Yellow | Green | The live trace distinguished the last successful sync from the current assessment. A later manual sync added five articles. [Live trace](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_traces.md) |
| Grounding | Yellow | Yellow | Tool calls supply evidence, but Q01 treated a reading-status filter as verified without that field. |
| Bounded autonomy | Yellow | Green | The database denied agent self-approval and direct deletion. Two live approvals and two rejections succeeded through human review. [Role proof](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) · [Live review](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Evaluation | Yellow | Green | Both milestones have graded results for 15 questions. M6 also scored five agent runs. [Comparison](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md) |
| Measured value and cost | Yellow | Yellow | Costs and decision times are measured. The incremental benefit of chat or agent use is uncertain. |
| Adoption | Red | Yellow | I repeatedly used Discover and Explore. Joshua found a paper without help, but took almost a minute to locate chat and needed help to start the assessment. [Usage log](usage_log.md) · [Peer test](user_test.md) |
| Governance and accountability | Red | Yellow | Role-denial tests and human review are documented. The signed-out check confirmed the public article details and favorites list. Note recovery remains unverified. [Part B](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/agent_design.md#connected-as-agent_writer) |

**My biggest concern for the defense and Business Case is measured value and cost.** The data views helped me choose papers. I can measure the cost of a chat answer or an assessment, but I still need evidence that either helps me make a better choice than searching the library myself.

### Part E. Revised value hypothesis

My revised hypothesis is that the library earns its place in my routine when its filters help me find a paper worth reading and save it to revisit. In six reading decisions I used the data views every time. My median selection time fell from six minutes to one, and my median confidence rose from 1.5 to 2.5 out of five. Joshua used the date and category filters to narrow his choices to two papers. He also hesitated over whether the interest score measured AI content or relevance to me. That matters because a fast choice can still rest on a misunderstood rating. [Usage log](usage_log.md) · [Peer test](user_test.md)

I’m keeping four of six planned research sessions as a realistic adoption target. My log counts uses, so it cannot yet confirm how many planned sessions I attended. Four chatbot wins over SQL on five questions looks too ambitious with the current tools, especially for questions about my private notes. I’ll keep the five-question comparison in section 3 as the test of whether chat adds enough value to justify its cost.

Chat earned 5.5/15 in M5 and 5/15 in M6, with one fully correct decline out of three in each. The agent passed four of five scored runs. Joshua recognized that the chatbot could not answer the media-attention question. He approved an assessment after I clarified how to start it. Those observations show he could use both features. My strongest evidence of better reading decisions still comes from the data views. [M5 evaluation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_m5.md) · [M6 evaluation](https://github.com/khoekstr/bsad6153-taylor/blob/3f2835f/docs/eval_report.md)

**7.3 drafting disclosure.** I used Codex to organize the permissions evidence, calculate the log comparisons and draft the scorecard and value hypothesis from my records. I wrote the usage log and first-time test notes.
