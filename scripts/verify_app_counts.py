"""Compare the three public browsing counts against independent read-only SQL."""
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import conninfo_to_dict
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
SQL = """
WITH public_collection AS (
    SELECT w.publication_date
    FROM public.works AS w
    JOIN LATERAL (
        SELECT a.summary
        FROM public.work_assessments AS a
        WHERE a.work_id = w.work_id
          AND a.assessed_by = 'ai'
        ORDER BY a.first_seen_at DESC, a.assessment_id DESC
        LIMIT 1
    ) AS latest ON latest.summary ~ '[^[:space:]]'
    WHERE w.ai_scope = 'in_scope'
      AND (
          w.source = 'openalex'
          OR (w.source = 'upload' AND w.source_url ~* '^https?://')
      )
),
bounds AS (
    SELECT (now() AT TIME ZONE 'UTC')::date AS today
)
SELECT
    count(*) FILTER (
        WHERE publication_date BETWEEN today - 89 AND today
    ) AS published_last_90_days,
    count(*) AS total_papers,
    count(*) FILTER (
        WHERE publication_date BETWEEN today - 29 AND today
    ) AS published_last_30_days
FROM public_collection
CROSS JOIN bounds;
""".strip()


def displayed_count(app, description, empty_message):
    if app.error or app.exception:
        sys.exit("The app failed while verifying " + description)
    for caption in app.caption:
        match = re.search(r"of ([\d,]+) " + description, caption.value)
        if match:
            return int(match[1].replace(",", ""))
    if any(info.value == empty_message for info in app.info):
        return 0
    sys.exit("Missing count for " + description)


def main():
    load_dotenv(ROOT / "app/.env", override=False)
    url = os.environ.get("APP_DATABASE_URL")
    if not url or conninfo_to_dict(url).get("user", "").split(".")[0] != "library_web_reader":
        sys.exit("Check the public reader setting in app/.env.")
    with psycopg.connect(url, connect_timeout=8) as conn:
        conn.read_only = True
        if conn.execute("SELECT current_user").fetchone()[0] != "library_web_reader":
            sys.exit("Unexpected database role.")
        # Migration 011 enforces this predicate via RLS. The role cannot select ai_scope directly.
        reader_sql = SQL.replace("w.ai_scope = 'in_scope'", "TRUE")
        direct = conn.execute(reader_sql).fetchone()

    sys.path.insert(0, str(ROOT))
    app = AppTest.from_string("from app.streamlit_app import main\nmain()").run(timeout=90)
    recent = displayed_count(app, "papers published in the last 90 days", "No papers published in the last 90 days.")
    app.radio(key="public_view").set_value("Explore").run(timeout=90)
    if any(app.date_input(key=k).value is not None for k in ("start_date", "end_date")):
        sys.exit("Explore applied a date filter on first entry.")
    total = displayed_count(app, "matching papers", "No matching papers.")
    app.selectbox(key="date_range").select("30 days").run(timeout=90)
    month = displayed_count(app, "matching papers", "No matching papers.")
    displayed = (recent, total, month)
    checks = (
        ("Published in the last 90 days", "Recent Publications"),
        ("Total public papers", "Explore with both dates blank and all other filters clear"),
        ("Published in the last 30 days", "Explore with Range set to **30 days**"),
    )
    rows = [f"| {metric} | {view} | {ui:,} | {db:,} | {'Match' if ui == db else 'Mismatch'} |"
            for (metric, view), ui, db in zip(checks, displayed, direct)]
    report = [
        "## Public library count verification", "",
        f"Checked {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} against the live Supabase collection "
        "using the signed-out Streamlit views and a separate read-only SQL connection.", "",
        "| Measure | Where to verify in the app | App | SQL | Result |", "|---|---|---:|---:|---|", *rows, "",
        "Use the total after **of** in each results caption. The date windows include today (UTC) "
        "and the preceding 89 or 29 calendar days. The unfiltered Explore total also includes undated papers.", "",
        "## Verification SQL", "",
        "Run this query in the Supabase SQL editor. The automated check uses the public reader role, "
        "whose row-level policy already enforces the in-scope condition.", "",
        "```sql", SQL, "```", "",
    ]
    if displayed != direct:
        sys.exit("Counts differ.\n" + "\n".join(rows))
    with (ROOT / "docs/app_verification.md").open("a", encoding="utf-8") as evidence:
        evidence.write("\n\n" + "\n".join(report) + "\n")
    print(*rows, sep="\n")


if __name__ == "__main__":
    try:
        main()
    except psycopg.Error as error:
        sys.exit(f"Database check stopped ({error.sqlstate or type(error).__name__}).")
