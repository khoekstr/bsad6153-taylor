# AI Research Discovery app

Run from the repository root with the existing `requirements.txt` dependencies installed.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

The public site and the private notebook use separate server-side connections. Setup is below.

## Public views

- Recent Publications lists five papers per page, newest first, covering today and the preceding 89 UTC dates.
- Explore searches titles, abstracts and summaries. Category, topic and minimum-score choices reflect the other filters. A preset counts back from the editable end date.
- Cards show publication date and summary. Details includes category and topic, available authors and publication, estimated interest, study limits, and the article link.
- The public reader sees curated works with saved summaries. Private notes and owner ratings are loaded through the authenticated notebook role only. Favorites use the ID-only public projection.

## Freshness and caching

The banner follows `db/sync_status.sql`: only completed, non-preview, successful live discovery counts. Successful previews, same-day skips, and targeted maintenance cannot advance discovery freshness. The age is calculated at render time from the cached timestamp. A warning appears after 96 hours, when no qualifying success exists, when the timestamp is invalid, or when history cannot be read.

The ongoing workflow is configured for Monday/Thursday at 08:15 America/Chicago, including daylight saving time. GitHub runs the workflow from `main`. The app reads actual history. A successful discovery does not establish that all stored source metadata and AI assessments are current.

Public SELECT results use `st.cache_data` with a **900-second (15-minute) TTL**, much shorter than the planned three/four-day sync gaps. This avoids repeated database work on every interaction while letting new papers and assistant-updated assessments appear within about 15 minutes on the next render. A longer TTL would delay those changes. A very short TTL would increase database load. Date-sensitive queries include the current UTC date in their cache inputs. A connection fingerprint separates configurations without putting the connection string in cache arguments. Database failures raise safe exceptions and are not cached as empty results.

## Owner notebook

Kara signs in with Google and selects **My notes** in a card’s Details. One Save appends a dated note, quote or reference and records changes to the article’s reading status, rating and favorite flag in one transaction. My reading supports status, rating and text filters. The notebook includes older imported entries and private references. Private results bypass the shared cache.

### Local and Render setup

1. Install the project dependencies with `python -m pip install -r requirements.txt`. The Streamlit authentication extra supplies Authlib.
2. From a machine with the local administrator connection, run `python scripts/setup_web_database.py` from the repository root. An empty database needs the [current schema](../docs/schema.md#installation-order-for-an-empty-database) first. The existing Supabase project already has it. The script creates both website logins on first use, writes their connection URLs to ignored `app/.env`, and applies the public and notebook grants. On reruns it reapplies website permissions and verifies access without changing passwords. For existing logins, supply their URLs in `app/.env` or the process environment.
3. Create a Google OAuth **Web application** client with the OpenID, email and profile scopes. Register the exact callback for each environment: `http://localhost:8501/oauth2callback` locally and `https://YOUR-RENDER-DOMAIN/oauth2callback` on Render. For a Google consent screen in testing mode, add Kara's Google account as a test user. [Google sign-in with Streamlit](https://docs.streamlit.io/develop/tutorials/authentication/google)
4. Copy `app/google.example.toml` to ignored `.streamlit/secrets.toml` locally. Fill in the client ID, client secret, matching callback, and a random cookie secret. Generate a separate cookie secret for each environment, for example with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. On Render, use a **secret file** named `secrets.toml` with the production callback. The app configuration looks for that file in `/etc/secrets`. Set `APP_DATABASE_URL` to the generated **library_web_reader** URL and `NOTEBOOK_DATABASE_URL` to the generated **library_notebook** URL. Keep the administrator URL off the web service. The chatbot and reviewer use `app_reader` through `CHATBOT_DATABASE_URL`. [Render environment and secret files](https://render.com/docs/configure-environment-variables)
5. Start the app and sign in with Kara's Google account. With the owner setting empty, **Set up owner access** shows the signed-in account's own Google subject ID. Copy that ID into `NOTEBOOK_GOOGLE_SUB` in ignored `app/.env` locally or Render's environment settings. Restart. The server requires the configured Google subject, Google issuer, an authenticated session, and a current identity token before each private database operation. An expired session can sign out and back in. Enrollment requires changing server settings.
6. In Recent Publications or Explore, open **My notes** on a paper. Save an entry, sign out, then sign back in and reopen **My notes** to verify persistence. Check that a signed-out browser and a different Google account can browse public papers and cannot access notes.

Only the notebook role can append notebook entries from the app. It can revise private notes and user assessments. Public visitors cannot use that role. The dedicated public reader has column-level grants and row policies. The older `app_reader` login has wider read access for the Milestone 2 and 3 course checks and cannot be used as the public browsing login.

## Verification and deployment

### Kara's favorite reads

Migration 012 introduced public favorites. Migration 014 changed their source to the latest active owner assessment in reading notes. The public favorites view exposes the article ID and
display order for eligible, AI-summarized articles starred by Kara. Visitors
can browse five per page. New stars appear first. Older stars with unknown
dates follow in descending publication order.

Migration 013 added author details and reference-only private notes. To change a favorite, open **Details → My notes**, change **Include in Kara’s favorite reads**, and save.

Run the focused offline tests from the repository root.

```powershell
.\.venv\Scripts\python.exe -m unittest app.test_streamlit_app app.test_notebook -v
```

Before submission, run `python scripts/verify_app_counts.py` to compare Recent Publications (90 days), unfiltered Explore (total), and Explore with the 30-day range against direct SQL. The results and query are saved in `docs/app_verification.md`. After provisioning, set `TEST_WEB_DATABASE=1` and run `python -m unittest app.test_notebook_database -v` with the website credentials. The tests exercise public access denials and an owner insert/retry inside a rolled-back transaction. Offline tests supplement the student's live verification evidence.

## Chat, assessment review, and manual discovery

Set the following values in ignored `app/.env` for local use or in Render's service environment for deployment. Use the same library database for every connection.

| Feature | Connection and settings |
|---|---|
| Public browsing | `APP_DATABASE_URL` as `library_web_reader` |
| Owner notebook | `NOTEBOOK_DATABASE_URL` as `library_notebook`, `NOTEBOOK_GOOGLE_SUB`, and the configured Google sign-in |
| Chat | `CHATBOT_DATABASE_URL` as `app_reader`, `OPENAI_API_KEY`, and the private instructor sign-in via `APP_PASSWORD` or the owner's Google sign-in |
| Assessment and review | `AGENT_DATABASE_URL` as `agent_writer` creates proposals. The owner reviews them through `CHATBOT_DATABASE_URL`. Single-item decisions can include a private note. |
| Owner discovery and removal | `MANUAL_SYNC_DATABASE_URL` as `manual_sync` and `OPENALEX_API_KEY` for OpenAlex retrieval |

In GitHub Actions, **Library sync → Run workflow** runs the normal pipeline, including its same-day guard. In Admin View, **Retrieve articles from OpenAlex** requests an extra discovery batch directly on Render. The website deploys from `main`; a free Render service can take about a minute to wake. [Live website](https://karataylor.live)
