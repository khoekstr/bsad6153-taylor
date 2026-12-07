# BSAD 6153 Project: &lt;AI Research and Knowledge Management Agent&gt;

**Student:** Kara Taylor
**My decision:** What AI material should I read or watch next, given my available time, learning interests, and what I have already consumed?
**Website:** [AI Research Discovery](https://karataylor.live)

To run the app locally against the configured library database, open a terminal in the repository root, activate your Python 3.12
virtual environment, and run `python -m pip install -r requirements.txt`.
Configure the public reader's `APP_DATABASE_URL` in the ignored `app/.env` as
described in [app setup](app/README.md). Run `python -m streamlit run app/streamlit_app.py`
and open the local URL printed in the terminal.

For a new database, follow the [installation order through migration 019](docs/schema.md#installation-order-for-an-empty-database). The [current data dictionary](docs/data_dictionary.md#current-storage-verified-december-7-2026) identifies where reading notes, published assessments and proposal decisions are stored.

GitHub Actions discovers papers through OpenAlex and stores them in Supabase. The owner reviews proposed AI assessments in Admin View. Approval publishes the assessment to the library. Signed-in users can ask the chatbot questions grounded in library queries.

---

## Setting up your computer (Week 1 Setup)

You need a **Windows 10/11 or macOS computer where you can install software**, Git, Python 3.12, and your AI
coding agent (Claude Code, Codex, Antigravity, or Copilot). Let your agent help with the installs, but read
every command before you approve it, and keep auto-approve off.

1. **Clone this repository** into a short folder path that isn't synced by OneDrive or Dropbox, for example
   `C:\dev\bsad6153` on Windows or `~/dev/bsad6153` on macOS.
2. **Create and activate a virtual environment** from the project folder:

   | | Windows (PowerShell) | macOS (Terminal) |
   |---|---|---|
   | Create | `py -3.12 -m venv .venv` | `python3.12 -m venv .venv` |
   | Activate | `.venv\Scripts\Activate.ps1` | `source .venv/bin/activate` |

   You'll see `(.venv)` at the start of your prompt when it's active. Activate it every time you open a new terminal.
3. **Install the packages:** `pip install -r requirements.txt`
4. **Create your secrets file:** copy `.env.example` to `.env`, and put a fake value on the `TEST_SECRET=` line.
5. **Check everything:** `python scripts/check_setup.py` should end with `Setup OK`.
6. **Try the website:** `streamlit run app/streamlit_app.py` opens it in your browser. Press Ctrl+C to stop it.

### Working with your AI agent

- **You approve every command.** Read it first, and if you don't understand it, ask the agent what it does.
- **Ask for a plan before code:** "Before writing anything, tell me your plan."
- **Never paste a real key into the chat,** and never ask the agent to print your `.env` file.
- **The agent never gets the owner database password or deploy tokens.** That's how agents delete databases.
- **Record what you directed, read, verified, and decided** in each pull request's AI review log.

---

## Project layout

| Folder | What goes there | When |
|---|---|---|
| `ingest/` | Fetch, load, and sync code | Weeks 1&ndash;3 |
| `db/` | `schema.sql`, `roles.sql`, `queries.sql` | Weeks 2&ndash;6 |
| `docs/` | Data dictionary, logs, reports (see `docs/README.md`) | Every week |
| `evals/` | Golden questions and evaluation runs | Weeks 3&ndash;7 |
| `app/` | Your website (Streamlit) | Weeks 4&ndash;6 |
| `examples/` | A reference tool-using chatbot loop | Week 5 |
| `scripts/` | Setup and database checks | Weeks 0&ndash;2 |
| `data/sample/` | A small sample of raw API data (large downloads go in `data/raw/`, which Git ignores) | Week 1 |

## Secrets: where each one lives

| Secret | On your computer | On Render (website) | In GitHub Actions (sync) |
|---|---|---|---|
| `DATABASE_URL` (owner) | `.env` | **never** | Actions secret |
| `APP_DATABASE_URL` (course checks as `app_reader`) | root `.env` | never | if course checks need it |
| `APP_DATABASE_URL` (website as `library_web_reader`) | `app/.env` | environment setting | no |
| `NOTEBOOK_DATABASE_URL`, `NOTEBOOK_GOOGLE_SUB` | `app/.env` | environment settings | no |
| Google sign-in client and cookie secret | `.streamlit/secrets.toml` | secret file | no |
| `AGENT_DATABASE_URL` | `.env` | environment setting | no |
| LLM key, `APP_PASSWORD` | `.env` | environment setting | no |
| `CHATBOT_DATABASE_URL` (`app_reader`) | `app/.env` | chatbot queries and owner proposal review | no |
| `MANUAL_SYNC_DATABASE_URL` (`manual_sync`) | `app/.env` | owner intake and removal | no |
| `OPENALEX_API_KEY` | `.env` for ingestion and `app/.env` for manual discovery | owner discovery | Actions secret |

`.env.example` lists the names only. If a secret ever leaks, revoke or rotate it first, then tell the instructor.

---

## Deploying on Render (Week 4)

I deploy the live AI Research Discovery website on Render from the `main` branch of this repository.

1. Use the Render service address or configure a custom domain.
2. In Render, choose **New &gt; Blueprint**, pick this repository, and enter each secret when asked.
   (`render.yaml` describes the service.) Or create a **Web Service** by hand with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `streamlit run app/streamlit_app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true`
   - Set `PYTHON_VERSION=3.12.4`, the service settings listed above, including the notebook owner ID. Configure the Google secret file as described in [app setup](app/README.md).
3. Under **Settings &gt; Custom Domains**, add your domain, then add the DNS records Render shows you at your
   registrar. Ask your agent to explain each record before you add it. HTTPS turns on automatically.
4. Free services sleep when idle and take about a minute to wake. Say so on your site.

---

## Troubleshooting

- **`pip install` fails with "No such file or directory" on Windows:** the folder path is too long. Move the
  project to a short path such as `C:\dev\bsad6153` and recreate `.venv`.
- **PowerShell says running scripts is disabled when you activate:** use Command Prompt instead and run
  `.venv\Scripts\activate.bat`, or ask the instructor. Don't change system security settings without asking.
- **`python` opens the Microsoft Store or isn't found:** use `py -3.12` on Windows or `python3.12` on macOS.
- **The database check can't connect:** use Supabase's Session pooler string, check the password, and check
  that your Supabase project isn't paused.

---

## Project Proposal (Week 1)

**Data source and backup.** My primary source is the [OpenAlex API](https://help.openalex.org/api/),
which supplies scholarly works and related authors. The first successful run collected
500 unique works and 1,451 author records. My backup is the
[Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/),
using works and related journal records. Switching would require a different importer;
Crossref does not replace OpenAlex's author profiles directly, and abstract coverage varies.

**Decision and workflow.** My decision is what AI material to read or watch next,
given my available time, interests, and prior reading. My [baseline log](docs/baseline_log.md)
documents browsing YouTube, LinkedIn, The Rundown AI, and OpenAlex. I struggle to judge
unfamiliar sources, see beyond headlines, and recognize repeated information. The log
also revealed an interest in retaining ideas and connecting readings for future research.
The system should combine a broad AI reading library with private notes, reading status,
and personal ratings. It should offer understandable summaries and distinguish newly
published material from material that is new to me. I will assess improvement through
selection time, abandoned or repetitive selections, and my usefulness ratings.

**Agent idea, first draft.** By Week 6, I want an agent within my personal AI reading website that helps me choose what to read and connect my own thinking across readings. The database would hold source information alongside my private notes, questions, quotations, reading status, and personal ratings. Through a chatbot, I could ask “What should I read in 15 minutes?” or “How does this relate to questions I raised earlier?” The agent would create a proposed reading list, explain relevance and novelty, and identify connections between sources and thoughts I have recorded. It could bring back an earlier question when a new article offers supporting evidence, a conflicting finding, or another perspective. My ideas would remain clearly distinguished from AI suggestions, and I would decide which connections are useful. The first agent action would be to save a proposed reading-and-connections brief for my review, linking recommendations to my notes and the original sources. Over time, these reviewed connections could help me organize references and develop my own research questions or proposal.

**Risks.** Rate limits, exhausted allowances, and expired or revoked keys could interrupt
collection; bounded retries, clear errors, and private key replacement address these.
Repeated downloads increase storage, so raw files stay outside Git. Missing metadata,
version duplicates, and search bias can weaken recommendations. OpenAlex's CC0 metadata
statement and broader service terms need reconciliation before public display; metadata
access does not authorize redistributing articles. Personal notes must remain private.
These limitations are documented in the [data dictionary](docs/data_dictionary.md).

## Historical Milestone 2 load and verification

The original [database design](docs/schema.md) used five core tables: works, authorships,
reading_notes, work_assessments, and work_connections.
It supports uploads, multiple editable notes, one current user assessment per work,
AI assessment history, and multiple category choices with user overrides.

To validate the existing reviewed OpenAlex selection without connecting to a database:

```powershell
.\.venv\Scripts\python.exe ingest/load.py --dry-run
```

After configuring the Session pooler in local `.env`, check the connection with
`python scripts/check_db.py`. Apply `db/schema.sql` once to a **new** database before
running `python ingest/load.py`. The schema is not a migration for an existing draft.
The loader imports works and author credits, plus an approved private assessment batch
when supplied with `--assessments`. It does not generate assessments or invent personal
notes or generate work connections. Saved suggestions can be imported with
`--connections`. See [load instructions](ingest/README.md) for batch commands.
The November 8, 2026 verification recorded 570 works (504 OpenAlex and 66 manual references), 1,520
author credits, 481 abstract-only AI assessments, 65 excerpt-based AI assessments
(63 course cases, one reading-list summary, and one consultancy article), 11 user reading-status rows,
and 18 personal notes. Within the original 504 works, 23 have missing
or unusable abstracts; one now has a summary-based assessment and 22 remain
unassessed. The two personal-note references have no AI
assessment. See [assessment coverage and workflow](docs/data_dictionary.md#original-ai-assessment-coverage-and-imports)
and [live verification](docs/load_verification.md). There are 60 original
[AI-suggested connections](docs/schema.md#connection-types-and-original-import) across 61 works, covering all 46
highest-rated works, plus 80 course-source connections representing 32 case
comparisons, including all eight weekly success/failure pairs. Suggestions are
usable immediately without user approval. Course assessments use the supplied
brief summaries, not independently reviewed linked articles.

## Credits

Scholarly metadata comes from [OpenAlex](https://openalex.org/), which releases its
dataset under [CC0](https://help.openalex.org/data/how-its-built/). The site links
to original publications for authors' text and labels its own AI summaries and
interest scores. Public browsing uses saved assessments. Any Milestone 5 chatbot
or agent that spends LLM credit must require sign-in before making model calls.


## Ongoing collection updates

The updated `Library sync` workflow is configured for **Monday and Thursday at
08:15 America/Chicago**, using `15 8 * * 1,4` with the IANA timezone setting.
This keeps the same local time across daylight saving changes. The minute was
chosen away from the start of the hour to reduce exposure to busy trigger times.
The schedule becomes active after these changes reach the default branch, `main`.

`scripts/schedule_window.py` permits scheduled and explicit manual runs on main.
The expired November date gate has been removed. Cron owns the cadence, so a
delayed scheduled event can still run. The daily completion guard, five-paper
limit, bounded requests, transaction safety, and separate AI assessment workflow
continue to apply. A successful twice-weekly schedule can add up to ten papers
per week. Manual runs can add more on other days.

The public app warns after more than four days without a completed successful
live discovery. This is a monitoring threshold. The curated library has no finite
worst-case guarantee of new-paper coverage or current metadata for every stored
paper. Previews, same-day skips, and targeted maintenance do not advance discovery
freshness. AI assessments and personal feedback updates remain separate.

For the public app, run `streamlit run app/streamlit_app.py` from this folder.
Public SELECT results use a 15-minute `st.cache_data` TTL, shorter than the
three/four-day update gaps. This balances timely changes with repeated database
load. Kara can sign in with Google to save private notes, quotations, references,
and reading progress. Saving a note never triggers a recommendation update.
The website uses separate public and notebook database logins. See the
[app setup and verification instructions](app/README.md).

GitHub's scheduling behavior and timezone syntax were checked against the
[official workflow documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onschedule)
and [schedule event documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Milestone 3: four-day sync trial (historical)

The original `Library sync` workflow requested runs twice daily at
**08:00 and 14:00 America/Chicago (14:00 and 20:00 UTC), November 13-16, 2026**.
The afternoon run provides a second opportunity if the morning trigger is missed
or its sync fails. The existing daily guard permits only one completed discovery
per UTC day: after a successful morning discovery, the afternoon run records
`already_completed_today` with zero additions or updates. This preserves the
limit of five new papers per day for this small personal reading library.
The maximum is 20 scheduled additions plus at most five from the manual setup run.
Existing articles, notes, and assessments are not automatically refreshed.

The year/date guard in `scripts/schedule_window.py` prevents scheduled data pulls
outside that four-day window, including future November cron occurrences. This
is a finite trial, not an ongoing freshness guarantee. GitHub can delay or drop
scheduled events; eight planned trigger times span 78 hours, allowing evidence of at least
three successful scheduled runs spanning 48 hours. Verify actual times, not just
planned dates. Failed or missed runs are not automatically extended past the trial.

Repository Actions secrets `DATABASE_URL` (Supabase Session pooler, owner) and
`OPENALEX_API_KEY` enter only the sync step's environment. No secret values are
stored in the workflow. APP_DATABASE_URL is not required by the scheduled writer.
No AI API key is configured: collected papers remain assessment-pending and no
AI assessment charges are incurred by this workflow.

Use Actions -> Library sync -> Run workflow -> main for an explicit manual run.
Leave dry_run false to save the new papers; true previews them and retains only
the audit row. Scheduled events always use `--trigger schedule`; manual starts
use `--trigger manual`. Manual runs do not satisfy the scheduled-run requirement.
The workflow runs offline tests before using credentials. Failed or partial syncs
exit nonzero and show a failed job; email delivery depends on GitHub notification
settings. Raw downloads and personal data are not uploaded as workflow artifacts.

Both scheduled and manual syncs run only from main. Branch pushes to
milestone-3-sync run secretless validation only. GitHub requires the workflow on
the default branch before workflow_dispatch can run: validate the branch, merge
PR 1, then verify a manual main run before the schedule begins. This resolves the
assignment's conflicting instruction to manually dispatch before the first merge.

Run `python scripts/status.py` locally as app_reader for the last successful
live discovery, last committed work change, and seven-day counts. See
[run-history definitions](docs/schema.md#sync-run-fields-and-outcomes), [sync behavior](ingest/README.md#scheduled-sync),
and [search controls](ingest/README.md#scheduled-sync). Parts E-H and the student's
final review will be a separate milestone-3 pull request.
