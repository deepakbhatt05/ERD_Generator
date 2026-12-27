-- ERD Generator export for PostgreSQL 11+.
-- Reads table and column names only, never your data.
--
-- Easiest: run this in pgAdmin or any SQL client, select the whole result grid, copy it with
-- headers, and paste into the app. Or from a terminal:
--   psql --csv -d YOUR_DB -f sql/postgres.sql > schema.csv
SELECT
    CASE WHEN n.nspname = 'public' THEN c.relname ELSE n.nspname || '.' || c.relname END AS "Table",
    a.attname AS "Column",
    format_type(a.atttypid, a.atttypmod) AS "Type",
    CASE WHEN EXISTS (
        SELECT 1 FROM pg_constraint p
        WHERE p.conrelid = c.oid AND p.contype = 'p' AND a.attnum = ANY (p.conkey)
    ) THEN 'YES' ELSE 'NO' END AS "Primary Key",
    CASE WHEN fk.target IS NULL THEN 'NO' ELSE 'YES' END AS "Foreign Key",
    COALESCE(fk.target, '') AS "References"
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
LEFT JOIN LATERAL (
    SELECT CASE WHEN rn.nspname = 'public' THEN rc.relname ELSE rn.nspname || '.' || rc.relname END
           || '.' || ra.attname AS target
    FROM pg_constraint f
    CROSS JOIN LATERAL unnest(f.conkey, f.confkey) AS k (col, refcol)
    JOIN pg_class rc ON rc.oid = f.confrelid
    JOIN pg_namespace rn ON rn.oid = rc.relnamespace
    JOIN pg_attribute ra ON ra.attrelid = f.confrelid AND ra.attnum = k.refcol
    WHERE f.conrelid = c.oid AND f.contype = 'f' AND k.col = a.attnum
      AND NOT rc.relispartition
) fk ON true
WHERE c.relkind IN ('r', 'p')
  AND NOT c.relispartition
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
ORDER BY 1, a.attnum;
