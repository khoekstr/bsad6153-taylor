# Public library count verification

Checked 2026-11-23 19:42 UTC as `library_web_reader`. Read the signed-out Discover caption with Streamlit AppTest and ran the SQL below directly against Supabase in a separate read-only connection.

| Number | App | Direct SQL | Result |
|---|---:|---:|---|
| Public papers | 591 | 591 | Match |
| Published in 30 days | 21 | 21 | Match |
| Awaiting an AI interest score | 41 | 41 | Match |

The recent window includes today and the preceding 29 UTC dates. The assessment check reads the newest AI assessment for each eligible paper.

```sql
SELECT count(*) AS total,
       count(*) FILTER (WHERE w.publication_date BETWEEN
           (now() AT TIME ZONE 'UTC')::date - 29 AND
           (now() AT TIME ZONE 'UTC')::date) AS recent,
       count(*) FILTER (WHERE (
           SELECT a.value_rating FROM public.work_assessments a
           WHERE a.work_id = w.work_id AND a.assessed_by = 'ai'
           ORDER BY a.first_seen_at DESC, a.assessment_id DESC LIMIT 1
       ) IS NULL) AS awaiting
FROM public.works w
WHERE w.source = 'openalex'
   OR (w.source = 'upload' AND w.source_url ~* '^https?://');
```
## 2026-11-29 — Public display eligibility check

The earlier SQL counted 598 papers that matched the source filter. The public site also requires each paper to be in scope and have a nonblank summary in its latest AI assessment. The SQL breakdown placed 23 papers outside the public scope and found 19 more in scope with a blank or missing summary. That left 556 eligible papers, matching the site's total. [Public scope rule](../db/migrations/011_ai_collection_scope.sql#L7) · [Website query](../app/streamlit_app.py#L39)

The site displayed **556 public papers, 5 published in 30 days, and 0 awaiting an AI interest score**. The breakdown confirmed the total. The recent and awaiting counts still need a direct SQL comparison.

Run this query in the same SQL session used for the breakdown. It selects the latest AI assessment first, then calculates all three counts from the eligible papers. The date window includes today and the preceding 29 UTC dates.

```sql
WITH latest_ai AS (
    SELECT DISTINCT ON (work_id) work_id, summary, value_rating
    FROM public.work_assessments
    WHERE assessed_by = 'ai'
    ORDER BY work_id, first_seen_at DESC, assessment_id DESC
)
SELECT count(*) AS total,
       count(*) FILTER (
           WHERE w.publication_date BETWEEN
               (now() AT TIME ZONE 'UTC')::date - 29 AND
               (now() AT TIME ZONE 'UTC')::date
       ) AS recent,
       count(*) FILTER (WHERE a.value_rating IS NULL) AS awaiting
FROM public.works AS w
JOIN latest_ai AS a USING (work_id)
WHERE w.ai_scope = 'in_scope'
  AND (w.source = 'openalex'
       OR (w.source = 'upload' AND w.source_url ~* '^https?://'))
  AND a.summary ~ '[^[:space:]]';
```
