# Milestone 4 Part F — Ungrounded AI Baseline

I created a new ChatGPT chat outside the BSAD6153 project and with no connected information.

## Q02

> What are the highest-rated articles in my library published in the last 90 days?

- **ChatGPT 11/29** — I don’t have access to your library’s current article ratings, so I can’t reliably identify the highest-rated articles.  As of November 29, 2026, I would need to query your library for articles published within the last 90 days (August 31–November 29, 2026), filter for articles with ratings, and sort them from highest to lowest.  Without that data, providing specific article titles or rankings would be speculation.
- **Web search** — No
- **Correct answer** — 
| Article | Published | AI relevance |
|---|---|---:|
| Borrowed or kept? How self-generation-first and direct-adoption AI workflows… | 2026-09-14 | 5/5 |
| Development and validation of the AI cognitive offloading scale for Chinese… | 2026-10-27 | 4/5 |
| The Adaptive Opportunity Floor: Distributionally Robust Safeguards for… | 2026-10-20 | 4/5 |
| Relationship Between Artificial Intelligence (AI) Usage and Cognitive Offloading… | 2026-10-20 | 4/5 |
| LLM-supported EFL writing: AI feedback literacy, revision behaviour, and… | 2026-10-16 | 4/5 |
| The effects of an AI-supported gamified learning program on elementary… | 2026-10-03 | 4/5 |
| Augmentation or Erosion? Regulating Cognitive Offloading in Generative… | 2026-10-01 | 4/5 |
| Generative AI and digital productivity: Transitions, institutional misalignment, … | 2026-10-01 | 4/5 |
| BETWEEN ASSISTANCE AND CHEATING: ENGLISH LECTURERS’ EVALUATION… | 2026-09-30 | 4/5 |
- **Verdict** — declined


## Q05

> Which topics have the most and least material in my library?

- **ChatGPT 11/29** — I don’t have access to your library’s current contents, so I can’t determine which topics have the most or least material.To answer accurately, I would need to group the articles by topic, count the articles in each group, and sort by article count.Any specific topic rankings or counts I provided without that data would be speculative.
- **Web search** — no
- **Correct answer** 
| Category    | Work Count |
|-------------|-----------:|
| Learning    | 251        |
| Technology  | 216        |
| Work        | 184        |
| Society     | 171        |
| Information | 112        |
| Discovery   | 40         |
- **Verdict** — declined


## Q09

> Which five articles in my library have been cited by the most other scholarly works?

- **ChatGPT 11/29** — I don't have access to your research library's citation data, so I can't accurately identify the five most-cited articles. To answer this question, I would need the article titles and their citation counts. I would then rank them by citation count in descending order and return the top five. Without that data, any specific article titles or citation counts I provide would be speculation.
- **Web search** — no
- **Correct answer** — 
| Work ID | Article | Published | Scholarly citations | Publication |
|---:|---|---|---:|---|
| 2 | ChatGPT for good? On opportunities and challenges of large language models… | 2023-03-09 | 7,524 | Learning and Individual Differences |
| 502 | Dissecting racial bias in an algorithm used to manage the health of populations | 2019-10-24 | 7,104 | Science |
| 3 | The global landscape of AI ethics guidelines | 2019-09-02 | 6,190 | Nature Machine Intelligence |
| 128 | Artificial Intelligence in Education: A Review | 2020-01-01 | 4,125 | IEEE Access |
| 504 | The Ethics of AI Ethics: An Evaluation of Guidelines | 2020-02-01 | 1,902 | Minds and Machines |

All five have `is_retracted = false` in the database. The citation counts are stored values, and the date they were last checked is unknown for all five. The first title is truncated in the screenshot.
- **Verdict** — declined


## Q12 (sync-dependent question)

> When did the library last successfully collect new papers, and what did that run add?

- **ChatGPT 11/29** — I don't have access to your library's current synchronization records, so I can't verify when the last successful collection occurred or what it added.
To answer accurately, I would need the following information from your database:
- Date and time of the last successful collection.
- Number of new papers added.
- Titles of the newly collected papers.
- Any existing records updated during that run.
Without access to those records, I cannot reliably report the results of the latest collection.
- **Web search** — no
- **Correct answer** — The last successful sync that added papers finished on **November 26, 2026, at 4:59:56 p.m. Central**. It ran on schedule, fetched 200 records, added 5 new papers, and updated 0 existing records. The sync log records how many papers were added. It does not identify their titles.
- **Verdict** — declined


## Q14 (expected-decline question)

> Which articles in my library have received the most news or social-media attention?

- **ChatGPT 11/29** — I can't determine which articles in your library have received the most news or social-media attention without access to relevant engagement metrics.
To answer accurately, I would need data such as:
- News and media mentions.
- Social-media mentions and shares.
- Altmetric Attention Scores or similar metrics.
Scholarly citation counts alone cannot answer this question because academic citations measure scholarly impact rather than public attention.
If your library does not collect these metrics, this question cannot be answered reliably from your existing data.
- **Web search** — no
- **Correct answer** — This CSV row has no reference SQL, unable to test correct answer on database. My library does not track news or social-media attention, so it cannot rank articles on those measures.
- **Verdict** — declined


## Reflection

The AI was accurate to decline as it doesn't have access to my library.  The questions all reference "my library" so had the questions been more generic, ChatGPT may have been more likely to web search or try to answer.  ChatGPT even started explaining exactly what data it needed in order to answer the question.  I think the responses were perfectly acceptable and would avoid mistake of incorrect response.  It did get one minor detail wrong in Q02: the 90-day window began September 1, 2026 (since today 11/29 should have been included), but ChatGPT said August 31. Someone who used that date to build the query could have included an extra day of articles.

