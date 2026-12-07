# Code tour

## December 7, 2026 Â· Follow one article

1. A scheduled or manually dispatched GitHub workflow calls `ingest/sync.py`. Follow `discover` for the OpenAlex requests and selection, then `upsert_rows` for the work and its author credits. The pipeline records the result in `sync_runs`. The owner's extra discovery button calls the same module with `--extra-discovery`. [Sync code](../ingest/sync.py) Â· [Workflow](../.github/workflows/sync.yml)
2. Admin View selects an eligible work and passes its ID to `assessment_agent.run`. The agent reads its stored source, and `save_proposal` checks the cited passage against the record before inserting a pending proposal. [Assessment code](../app/assessment_agent.py)
3. `assessment_card` shows the proposal and supporting passage. `review` checks owner sign-in and updates a pending decision through `app_reader`. Acceptance triggers publication in the same database transaction. A rejected work can be assessed again. [Review controls](../app/agent_workspace.py) Â· [Publication trigger](../db/migrations/017_assessment_value_reason.sql)
4. The public library uses `reader_connection` and `fetch_papers` to display eligible saved assessments. `freshness_banner` shows the last successful discovery check. Owner reading notes use a separate login and the latest active note assessment. [Public views](../app/streamlit_app.py) Â· [Notebook access](../app/library_access.py)
5. The chatbot reads library data through fixed tools. `_read_rows` checks the database identity and opens a read-only transaction. `answer_question` returns the answer with its tool trace and usage. [Chat tools](../app/chat_tools.py) Â· [Chat and trace](../app/chatbot.py)

## Original Milestone 4 review

The following line numbers and review marks describe the version reviewed for Milestone 4.

## [README.md](../app/README.md)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Explains how to set up, run and test the app. |
| (a) Database connection | N/A |
| (b) Queries | N/A |
| (c) Secrets | N/A |
| (d) Error handling | N/A |

## [google.example.toml](../app/google.example.toml)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Shows how to configure Google sign-in using placeholder values. |  
| (a) Database connection | N/A |
| (b) Queries | N/A |  
| (c) Secrets | N/A |  
| (d) Error handling | N/A |  

## [library_access.py](../app/library_access.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Connects to the database and reads or saves the owner’s reading activity. |  
| (a) Database connection | Line 53 opens the database connection. | ✔ |  |
| (b) Queries | 58 — Reads the current database role and login name. | ✔ |  |
|  | 68 — Lists notes with their paper details, optionally for one paper. | ✔ | Starts at line 68 |
|  | 95 — Adds a note unless the same submission key already exists. | ✔ |  |
|  | 102 — Reads the earlier note to check a repeated submission. | ✔ |  |
|  | 117 — Lists the owner’s assessments with their paper details. | ✔ |  |
|  | 125 — Removes a paper from favorites. | ✔ |  |
|  | 131 — Marks a paper as a favorite. | ✔ |  |
|  | 140 — Sets or clears a paper’s saved-for-later flag. | ✔ | 'come_back_to_it' more specifically |
|  | 152 — Saves the owner’s rating, reason, reading status and list choices. | ✔ | starts at 152 |
|  | 164 — Edits, marks deleted, or restores a note if its version still matches. | ✔ |  |
|  | 174 — Lists earlier versions of a note, newest first. | ✔ |  |
|  | 180 — Lists related papers whose connection has not been rejected. | ✔ |  |
|  | 192 — Collects rated papers, rating reasons and undeleted notes for recommendations. | ✔ |  |
|  | 197 — Saves or replaces the recommendation feedback. | ✔ |  |
|  | 200 — Reads the saved recommendation feedback. | ✔ |  |
| (c) Secrets | 19 — Reads the configured owner’s Google ID. | ✔ |  |
|  | 47 — Reads the public or notebook database URL selected at lines 43–45. | ✔ | with the updated roles library_notebook for owner and library_web_reader for public |
| (d) Error handling | 21–30 — Explains why a Google session cannot access the notebook. | ✔ |  |
|  | 41–42 — Blocks a private connection if the owner is not signed in. | ✔ |  |
|  | 48–52, 59–60 — Rejects a missing database URL or an unexpected database user. | ✔ | LibraryUnavailable error |
|  | 62–63 — Turns database errors into a message the app can display. | ✔ | temporarily unavailable |
|  | 90–93 — Rejects an empty note or invalid reading progress. | ✔ |  |
|  | 101–108 — Reports a conflict if a repeated submission differs from the earlier note. | ✔ |  |
|  | 147–150 — Rejects an invalid rating or reading status. | ✔ |  |
|  | 168–169 — Reports an edit conflict if the note could not be updated. | ✔ |  |

## [owner_workspace.py](../app/owner_workspace.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Displays article details and lets the owner manage notes and reading choices. |  
| (a) Database connection | N/A | 
| (b) Queries | 91 — Requests one article by ID. The query runs at `streamlit_app.py` line 126 on a cache miss. | ✔ |  |
|  | 18 — Sets the saved-for-later flag through `library_access.py` line 140. | ✔ |  |
|  | 39 — Saves a reading assessment through `library_access.py` line 152. | ✔ |  |
|  | 52, 59, 80 — Edit, delete or restore a note through `library_access.py` line 164. | ✔ |  |
|  | 54 — Reads note history through `library_access.py` line 174. | ✔ |  |
|  | 98, 162 — Read assessments through `library_access.py` line 117. | ✔ |  |
|  | 126, 161 — Read notes for one paper or the whole notebook through `library_access.py` line 68. | ✔ |  |
|  | 134 — Reads related papers through `library_access.py` line 180. | ✔ |  |
|  | 220 — Removes a favorite through `library_access.py` line 125. | ✔ |  |
| (c) Secrets | N/A |  
| (d) Error handling | 19–21 — Handles a failed saved-for-later change. | ✔ |  |
|  | 92–94 — Shows a message when the article is unavailable. | ✔ |  |

## [privacy.md](../app/privacy.md)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Explains the app’s privacy practices. | ✔ | This was needed for the google authentication sign in |
| (a) Database connection | N/A |  
| (b) Queries | N/A |  
| (c) Secrets | N/A | 
| (d) Error handling | N/A |  

## [streamlit_app.py](../app/streamlit_app.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Displays the research library and handles browsing, sign-in and navigation. | 
| (a) Database connection | Lines 125 and 315 request public connections through line 119. `library_access.py` line 53 opens them. | ✔ |  |
| (b) Queries | 126 — Counts public papers, papers in the date range and papers without an AI rating (`STATS_SQL`, line 56). | ✔ | return conn.execute(statement, parameters).fetchall()... "statement" returns the query, 56 has the STATS_SQL query |
|  | 126 — Lists topics and counts their papers (`TOPICS_SQL`, line 66). | ✔ | 126 "statement", verified SQL line too|
|  | 126 — Finds one public article by ID (`ARTICLE_SQL`, line 86). |  ✔ | 126 "statement", verified SQL line too |
|  | 126 — Finds papers matching the search and filters, one page at a time (`PAPERS_SQL`, line 94). |  ✔ | 126 "statement", verified SQL line too |
|  | 126 — Finds when the latest successful live discovery finished (`FRESHNESS_SQL`, line 110). |  ✔ | 126 "statement", verified SQL line too |
|  | 316 — Reads up to five favorites in display order. | ✔ |  |
|  | 253, 255 — Remove or add a favorite through `library_access.py` lines 125 and 131, respectively. | ✔ |  |
|  | 260 — Saves a note through `library_access.py` line 95. A repeated submission triggers the lookup at line 102 there. | ✔ |  |
|  | 345, 413 — Read saved recommendation feedback through `library_access.py` line 200. Line 413 also refreshes it through lines 192 and 197 there. | ✔ |  |
|  | 365 — Reads owner assessments through `library_access.py` line 117. | ✔ |  |
|  | 369 — Reads notebook entries through `library_access.py` line 68. | ✔ |  |
| (c) Secrets | 130 — Reads the public database URL. | ✔ |  |
|  | 223 — Checks the configured owner’s Google ID. | ✔ |  |
|  | 567 — Loads local settings if available. | ✔ |  |
| (d) Error handling | 131–132 — Reports a missing public database URL. | ✔ |  |
|  | 150–160 — Warns about missing, unreliable or overdue update times. | ✔ |  |
|  | 170–173 — Shows a warning if update history cannot be read. | ✔ |  |
|  | 183–200 — Checks external links and handles invalid addresses. | ✔ |  |
|  | 215–219 — Handles missing sign-in software or a failed Google sign-in. | ✔ |  |
|  | 221–225 — Explains owner access or setup problems. | ✔ |  |
|  | 262–266 — Reports a conflicting note submission or a failed save. | ✔ |  |
|  | 519–521 — Prompts for the end of an incomplete date range. | ✔ |  |
|  | 528–533 — Resets an empty later page or explains that no papers match. | ✔ |  |
|  | 616–619 — Displays errors when loading an article or owner page. | ✔ |  |
|  | 635–638 — Displays errors when loading a research view. | ✔ |  |

## [test_notebook.py](../app/test_notebook.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Tests owner access, notebook saves, retries and favorites using simulated data. |  
| (a) Database connection | N/A |  
| (b) Queries | N/A |  
| (c) Secrets | N/A |  
| (d) Error handling | 39–42, 58–60 — Check that unauthorized access and incorrect database roles are rejected. | ✔ |  |
|  | 75–76, 87–88 — Check that conflicting submissions and empty notes raise errors. | ✔ |  |
|  | 125–129 — Simulate a failed save and check that the page shows an error. | ✔ |  |

## [test_notebook_database.py](../app/test_notebook_database.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Tests what the public and notebook accounts can do in a configured database. |  
| (a) Database connection | 25, 36 — Request public and notebook connections. `library_access.py` line 53 opens each one. | ✔ |  |
| (b) Queries | 29 — Counts public papers, recent papers and papers awaiting assessment. | ✔ |  |
|  | 22 — Tries to read private notes using the statement from line 30. | ✔ |  |
|  | 22 — Tries to read private assessment details using the statement from line 31. | ✔ |  |
|  | 22 — Tests permission to insert notes using the statement from line 32. | ✔ |  |
|  | 22 — Tests permission to update ratings using the statement from line 37. | ✔ |  |
|  | 22 — Tests permission to delete notes using the statement from line 38. | ✔ |  |
|  | 39 — Finds the first paper ID for the test. | ✔ |  |
|  | 50 — Calls the note saver twice. `library_access.py` line 95 tries the insert each time and line 102 checks the retry. | ✔ |  |
|  | 51 — Finds the test note’s ID by its submission key. | ✔ |  |
|  | 53 — Reads the paper’s notes through `library_access.py` line 68. | ✔ |  |
| (c) Secrets | 18 — Loads local settings if available. | ✔ |  |
| (d) Error handling | 21–22 — Checks that each restricted query raises a permission error. | ✔ |  |
|  | 40 — Stops the test if there is no paper to use. | ✔ |  |

## [test_owner_changes.py](../app/test_owner_changes.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Tests recommendation ranking, rating checks and conflicting note edits with simulated data. |  
| (a) Database connection | N/A |  
| (b) Queries | N/A |  
| (c) Secrets | N/A |  
| (d) Error handling | 25–26 — Check that invalid ratings raise an error. | ✔ |  |
|  | 37–38 — Check that an outdated note edit raises an error. | ✔ |  |

## [test_streamlit_app.py](../app/test_streamlit_app.py)

| Item | Claim | ✔ or ✘ | Corrections |
|---|---|---|---|
| Purpose | Tests the public screens, search, favorites, update warnings and database access using simulated results. | 
| (a) Database connection | N/A |  
| (b) Queries | N/A |  
| (c) Secrets | N/A |  
| (d) Error handling | 100–103 — Check that an unexpected database user is rejected. | ✔ |  |
|  | 117–121 — Check that a connection failure hides sensitive details. | ✔ |  |
|  | 142–147 — Check that the app retries a failed connection. | ✔ |  |
|  | 284–290 — Check warnings for old or missing update history. | ✔ |  |
|  | 333–341 — Check what the page displays after a query fails. | ✔ |  |
