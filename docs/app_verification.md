# Public library count verification

Checked 2026-11-30 19:25 UTC against the live Supabase collection using the signed-out Streamlit views and a separate read-only SQL connection.

| Measure | Where to verify in the app | App | SQL | Result |
|---|---|---:|---:|---|
| Published in the last 90 days | Recent Publications | 49 | 49 | Match |
| Total public papers | Explore with both dates blank and all other filters clear | 578 | 578 | Match |
| Published in the last 30 days | Explore with Range set to **30 days** | 8 | 8 | Match |

Use the total after **of** in each results caption. The date windows include today (UTC) and the preceding 89 or 29 calendar days. The unfiltered Explore total also includes undated papers.

## Verification SQL

Run this query in the Supabase SQL editor. The automated check uses the public reader role, whose row-level policy already enforces the in-scope condition.

```sql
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
```

## Public reader write test

Checked 2026-12-11 15:30 UTC using `APP_DATABASE_URL` from the Render service environment. Both the login and current role were `library_web_reader`. Reading a public title succeeded.

```sql
UPDATE public.works SET title = title WHERE false;
```

PostgreSQL returned `permission denied for table works` (SQLSTATE `42501`). The transaction allowed writes so the error tests the role's grants. The statement targeted zero rows and the transaction was rolled back.
