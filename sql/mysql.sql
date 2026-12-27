-- ERD Generator export for MySQL / MariaDB.
-- Reads table and column names only, never your data.
--
-- Easiest: run this in MySQL Workbench (with your database selected), select the whole result
-- grid, copy it with headers, and paste into the app. Or from a terminal (tab-separated output
-- is accepted):
--   mysql --batch -u USER -p YOUR_DB < sql/mysql.sql > schema.tsv
SELECT
    c.TABLE_NAME AS `Table`,
    c.COLUMN_NAME AS `Column`,
    c.COLUMN_TYPE AS `Type`,
    CASE WHEN EXISTS (
        SELECT 1 FROM information_schema.KEY_COLUMN_USAGE p
        WHERE p.TABLE_SCHEMA = c.TABLE_SCHEMA AND p.TABLE_NAME = c.TABLE_NAME
          AND p.COLUMN_NAME = c.COLUMN_NAME AND p.CONSTRAINT_NAME = 'PRIMARY'
    ) THEN 'YES' ELSE 'NO' END AS `Primary Key`,
    CASE WHEN k.REFERENCED_TABLE_NAME IS NULL THEN 'NO' ELSE 'YES' END AS `Foreign Key`,
    CASE
        WHEN k.REFERENCED_TABLE_NAME IS NULL THEN ''
        WHEN k.REFERENCED_TABLE_SCHEMA = c.TABLE_SCHEMA
            THEN CONCAT(k.REFERENCED_TABLE_NAME, '.', k.REFERENCED_COLUMN_NAME)
        ELSE CONCAT(k.REFERENCED_TABLE_SCHEMA, '.', k.REFERENCED_TABLE_NAME, '.', k.REFERENCED_COLUMN_NAME)
    END AS `References`
FROM information_schema.COLUMNS c
JOIN information_schema.TABLES t
  ON t.TABLE_SCHEMA = c.TABLE_SCHEMA AND t.TABLE_NAME = c.TABLE_NAME AND t.TABLE_TYPE = 'BASE TABLE'
LEFT JOIN information_schema.KEY_COLUMN_USAGE k
  ON k.TABLE_SCHEMA = c.TABLE_SCHEMA AND k.TABLE_NAME = c.TABLE_NAME
 AND k.COLUMN_NAME = c.COLUMN_NAME AND k.REFERENCED_TABLE_NAME IS NOT NULL
WHERE c.TABLE_SCHEMA = DATABASE()
ORDER BY c.TABLE_NAME, c.ORDINAL_POSITION;
