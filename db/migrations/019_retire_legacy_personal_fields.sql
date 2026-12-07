-- Run once as postgres after migration 018 during the production pause.
-- Use the cleanup branch for evaluations until it merges. Earlier Q01 reads a retired column.
-- Retire personal fields on AI assessments. Keep current note fields and history.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
SET LOCAL TIME ZONE 'UTC';
LOCK TABLE public.work_assessments, public.reading_notes IN ACCESS EXCLUSIVE MODE;

DO $check$
BEGIN
    -- PostgreSQL can drop related constraints and indexes automatically even with RESTRICT.
    -- Stop if the catalog no longer matches the dependency review.
    IF EXISTS (
        SELECT 1
        FROM pg_catalog.pg_depend AS d
        JOIN pg_catalog.pg_attribute AS a
          ON a.attrelid = d.refobjid AND a.attnum = d.refobjsubid
        WHERE d.refclassid = 'pg_catalog.pg_class'::regclass
          AND ((a.attrelid = 'public.work_assessments'::regclass
                AND a.attname IN ('is_favorite', 'reading_status', 'come_back_to_it', 'starred_at'))
            OR (a.attrelid = 'public.reading_notes'::regclass AND a.attname = 'legacy_assessment'))
          AND NOT (
              (d.classid = 'pg_catalog.pg_constraint'::regclass AND d.objid IN (
                  SELECT oid FROM pg_catalog.pg_constraint
                  WHERE conrelid = 'public.work_assessments'::regclass AND contype = 'c'
                    AND conname IN ('work_assessments_check1','work_assessments_reading_status_check')
              ))
              OR (d.classid = 'pg_catalog.pg_trigger'::regclass AND d.objid IN (
                  SELECT oid FROM pg_catalog.pg_trigger
                  WHERE tgrelid = 'public.work_assessments'::regclass AND tgname = 'track_favorite_time'
              ))
          )
    ) THEN
        RAISE EXCEPTION 'An additional database object depends on a retired column. Migration stopped.';
    END IF;

    IF EXISTS (
        SELECT 1 FROM public.work_assessments
        WHERE assessed_by IS DISTINCT FROM 'ai'
           OR is_favorite IS NOT NULL OR reading_status IS NOT NULL
           OR come_back_to_it IS NOT NULL OR starred_at IS NOT NULL
    ) THEN
        RAISE EXCEPTION 'Personal data remains on work_assessments. Migration stopped.';
    END IF;

    -- Migration 014 encoded the original ID in import_key and its update time in assessed_at.
    -- Abort on an unknown populated field or a difference from the corresponding note.
    IF EXISTS (
        SELECT 1
        FROM public.reading_notes AS n
        CROSS JOIN LATERAL jsonb_each(n.legacy_assessment) AS legacy(key, value)
        WHERE legacy.value <> 'null'::jsonb
          AND legacy.value IS DISTINCT FROM CASE legacy.key
                WHEN 'assessment_id' THEN to_jsonb(substring(n.import_key FROM '^migration:assessment:([0-9]+)$')::bigint)
                WHEN 'assessed_by' THEN to_jsonb('user'::text)
                WHEN 'last_updated_at' THEN to_jsonb(n.assessed_at)
                WHEN 'first_seen_at' THEN to_jsonb(n.first_seen_at)
                WHEN 'is_favorite' THEN to_jsonb(n.is_favorite)
                WHEN 'reading_status' THEN to_jsonb(n.reading_status)
                WHEN 'come_back_to_it' THEN to_jsonb(n.come_back_to_it)
                WHEN 'starred_at' THEN to_jsonb(n.starred_at)
                WHEN 'work_id' THEN to_jsonb(n.work_id)
                WHEN 'value_rating' THEN to_jsonb(n.value_rating)
                WHEN 'value_reason' THEN to_jsonb(n.value_reason)
              END
    ) THEN
        RAISE EXCEPTION 'A historical assessment value differs from its note. Migration stopped.';
    END IF;
END
$check$;

-- Personal favorites and their timestamps are already saved by the owner notebook.
DROP TRIGGER track_favorite_time ON public.work_assessments;
DROP FUNCTION public.track_favorite_time() RESTRICT;
ALTER TABLE public.work_assessments
    DROP CONSTRAINT work_assessments_check1,
    DROP CONSTRAINT work_assessments_reading_status_check,
    DROP COLUMN is_favorite RESTRICT,
    DROP COLUMN reading_status RESTRICT,
    DROP COLUMN come_back_to_it RESTRICT,
    DROP COLUMN starred_at RESTRICT;
ALTER TABLE public.reading_notes DROP COLUMN legacy_assessment RESTRICT;

-- Resolve both views against the new layout before committing.
SELECT work_id, reading_status, is_favorite, come_back_to_it, starred_at
FROM public.latest_reading_assessments LIMIT 0;
SELECT work_id, position FROM library_display.favorite_reads LIMIT 0;
COMMIT;
