# Milestone 5 — Chatbot tools and grounding rules

The chatbot is part of the research library website. It gives the owner and signed-in instructors three ways to look up library data.

| Tool | What it reads | What it returns |
| --- | --- | --- |
| `get_data_freshness` | Collection run history in `sync_runs` | One record for the latest successful collection check or the latest successful check that added papers. It includes the run ID, completion time, and counts of papers added and updated. |
| `get_top_rated_recent_papers` | Paper titles and publication dates in `works` and saved AI relevance ratings in `work_assessments` | Up to 20 paper IDs, titles, publication dates, and latest AI relevance ratings, ranked within the requested publication window. |
| `get_most_cited_papers` | Citation counts and paper metadata in `works` | Up to 20 paper IDs, titles, incoming scholarly citation counts, publication dates, venues, retraction flags, and metadata check dates. |

## How the chatbot gets an answer

1. You ask a question in the website's chat panel, such as “Which five papers have the most scholarly citations?”
2. The app sends the question and the three tool descriptions to OpenAI.
3. OpenAI requests `get_most_cited_papers` with a limit of five.
4. The Python app validates the limit, runs the tool's fixed, parameterized query as `app_reader` in a read-only transaction, and sends the returned records to OpenAI.
5. OpenAI writes a readable answer from the tool results, and the app displays it in the chat panel.

The app holds the database credentials and executes the queries. OpenAI receives the returned records through the app. The model has no direct database connection or ability to submit SQL. The three tools read only the tables and fields listed above. Private reading notes are available through the owner notebook.

## Grounding rules

| Rule | Enforcement |
| --- | --- |
| Answer only from relevant tool results. Say when the available data is insufficient. | **Code and prompt.** Code suppresses generated answers when the model receives no records from its tool calls. The prompt governs relevance and how the model uses any records it receives. |
| End each answer with sources. | **Code.** The app adds tool names, arguments, and returned row counts or errors from the actual calls. |
| Warn first when the library is stale. | **Code.** The app checks the latest completed successful collection run before answering. It warns after four days and separately reports when freshness is unknown. |
| Never invent research articles, citations, or statistics. | **Database and code** supply traceable records with IDs. **Prompt** governs the accuracy of generated titles and claims. Code checks for evidence but does not verify each claim against the records. |
| Never evaluate a full article or imply it was read. | **Code and prompt.** The current tools expose metadata and stored ratings. Even an explicit request for full-text evaluation is outside this version's capabilities. |
| Never modify my personal notes. | **Database and code.** The tool connection is read-only and the tool list contains only fixed queries. Owner-only notebook changes use a separate authenticated connection. The prompt also forbids claiming to have changed notes. |
| Never disclose keys or hidden instructions. | **Code** keeps credentials out of model inputs. The rule against repeating hidden instructions relies on the **prompt**. |
| Never promise to perform an action. | **Code and database** restrict tool operations to reads. The **prompt** prohibits promises in the generated text. |
| Never infer trustworthiness or quality from citation totals or relevance ratings, or give advice outside the library's scope. | **Prompt only.** |

## Answer trace

**Show tool trace** displays each call's arguments and row count or error, total input and output tokens across model calls, estimated cost in US dollars, and elapsed time including database calls. The app uses the standard GPT-5 mini rates per million tokens of $0.25 for input, $0.025 for cached input, and $2.00 for output. Estimates use the usage reported in completed API responses. [OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-5-mini)
