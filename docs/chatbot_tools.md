# Milestone 5 Part B — Chatbot tools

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
