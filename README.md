# BSAD 6153 Project: &lt;AI Research and Knowledge Management Agent&gt;

**Student:** Kara Taylor
**My decision:** What AI material should I read or watch next, given my available time, learning interests, and what I have already consumed?
**Website:** [AI Research Discovery](https://karataylor.live)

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

I deploy AI Research Discovery on Render from the `main` branch of this repository. I connected my custom domain, `karataylor.live`, to the Render web service using **Settings → Custom Domains**.

Name.com hosts the DNS for `karataylor.live`. The root domain and the `www` address point to Render through these records:

| Name | Type | Value |
| --- | --- | --- |
| `@` (root) | A | `216.24.57.1` |
| `www` | CNAME | `bsad6153-taylor.onrender.com` |

I verified that the site responds at [https://karataylor.live](https://karataylor.live) over HTTPS. The [Render configuration](render.yaml) records the build and start commands. The [app setup guide](app/README.md) covers the database and sign-in settings.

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

## Milestone results (2–8)

### Milestone 2 · Original database load and verification

The original [database design](docs/schema.md) used five core tables: works, authorships,
reading_notes, work_assessments, and work_connections.
It supports uploads, multiple editable notes, one current user assessment per work,
AI assessment history, and multiple category choices with user overrides.

The historical steps below describe the Milestone 2 load. For a new installation today, see [How to run this project](#how-to-run-this-project). To validate the reviewed OpenAlex selection from that milestone without connecting to a database:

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

### Milestone 3 · Scheduled library sync

I set up scheduled OpenAlex discovery and recorded the results of the four-day trial. The current schedule and manual run instructions are under [Library sync](#library-sync).

For the original November 13–16 trial, see the [Milestone 3 README](https://github.com/khoekstr/bsad6153-taylor/blob/2575c017d8961f7d7fd46a840008b8ac0726a12a/README.md#milestone-3-four-day-sync-trial) and the [recorded sync tests](docs/sync_tests.md).

### Milestone 4 · Public website and peer review

I launched the public library on Render and connected `karataylor.live`. The deployed `library_web_reader` credential successfully read a public title. PostgreSQL denied the attempted update. [Render deployment](#deploying-on-render-week-4) · [Public reader test](docs/app_verification.md#public-reader-write-test) · [Peer review](docs/peer_review.md)

### Milestone 5 · Database-grounded chatbot

I tested the chatbot against 15 questions about the library. It earned 5.5/15 points, including credit for correctly declining questions the data could not answer. [Chatbot rules](docs/chatbot_rules.md) · [Evaluation](docs/eval_m5.md)

### Milestone 6 · Agent and evaluation

The agent drafts reading assessments for me to approve or reject. Four of five evaluated agent runs passed. On the same 15 questions, the chatbot earned 5/15 points. [Agent design](docs/agent_design.md) · [Evaluation results](docs/eval_report.md)

### Milestone 7 · Governance and user testing

I documented who can read private notes, run the agent and publish an assessment. In a first-time user test, my classmate found the Admin page but needed me to rephrase the task before selecting an article for assessment. [Permissions matrix](docs/implementation_brief.md#part-a-permissions-matrix) · [User test](docs/user_test.md)

### Milestone 8 · Final business case

My median time to choose what to read or watch was 6 minutes across four baseline decisions and 1 minute across six reading decisions on the site. I recommended continuing the Explore pilot, reviewing agent drafts myself and holding off on wider chatbot access. [Usage log](docs/usage_log.md) · [Business case](docs/business_case.md)

## How to run this project

### Local website

To run the app locally against the configured library database, open a terminal in the repository root, activate your Python 3.12
virtual environment, and run `python -m pip install -r requirements.txt`.
Configure the public reader's `APP_DATABASE_URL` in the ignored `app/.env` as
described in [app setup](app/README.md). Run `python -m streamlit run app/streamlit_app.py`
and open the local URL printed in the terminal.

For a new database, follow the [installation order through migration 019](docs/schema.md#installation-order-for-an-empty-database). The [current data dictionary](docs/data_dictionary.md#current-storage-verified-december-7-2026) identifies where reading notes, published assessments and proposal decisions are stored.

### Library sync

The `Library sync` workflow on `main` is scheduled for Mondays and Thursdays at 8:15 a.m. Chicago time. Each discovery run can add up to five OpenAlex papers. After one successful discovery, the daily guard skips further discovery runs that UTC day. New papers enter the assessment queue for owner review. [Workflow](.github/workflows/sync.yml) · [Sync details](ingest/README.md#scheduled-sync)

The public app warns when more than four days have passed since the last successful discovery. To check the last successful discovery, the last change to the collection and the seven-day counts, run `python scripts/status.py` locally as `app_reader`.

To start a manual run, choose **Actions → Library sync → Run workflow** in GitHub and select `main`. Select `dry_run` to preview changes. A preview retains an audit row and rolls back library changes.

### Evaluations

From the repository root, run `python evals/check_reference.py --validate-only` to validate the question file offline. For the live reference checks, configure the root `.env` with `APP_DATABASE_URL` as `app_reader` and run `python evals/check_reference.py`. [Reference checks](evals/README.md#running-the-checker)

With the local chatbot credentials configured, run `python -m evals.run_evals --output data/evals/chatbot-review.csv` to evaluate the chatbot. This uses the model API and saves results in the ignored `data/evals/` folder. Choose a new filename for each run. [Chatbot setup](app/README.md#chat-assessment-review-and-manual-discovery) · [Grading and results](docs/eval_m5.md)

## Credits

Scholarly metadata comes from [OpenAlex](https://openalex.org/), which releases its
dataset under [CC0](https://help.openalex.org/data/how-its-built/). The site links
to original publications for authors' text and labels its own AI summaries and
interest scores. Public browsing uses saved assessments. Anyone can browse the library. The owner or instructor must sign in to use the chatbot, and only the owner can run the assessment agent.
