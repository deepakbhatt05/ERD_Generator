-- ERD Generator export for Oracle Database 11g or later.
-- Reads table and column names only, never your data. Needs no special privileges.
--
-- Easiest: run this in SQL Developer (or any Oracle client), select all cells in the
-- result grid, copy them with headers, and paste them into the app.
-- Or export the grid to CSV (right-click the results > Export) and upload the file.
--
-- By default this exports the schema you are logged in as. To export another one,
-- replace the SYS_CONTEXT(...) expression on the next line with its name, e.g. 'HR'.
WITH cfg AS (SELECT SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA') AS owner FROM dual),
tbl AS (
    SELECT t.owner, t.table_name
    FROM all_tables t
    JOIN cfg ON cfg.owner = t.owner
    WHERE t.table_name NOT LIKE 'BIN$%'
      AND t.dropped = 'NO'
      AND t.nested = 'NO'
      AND t.secondary = 'N'
      AND t.table_name NOT IN (SELECT m.mview_name FROM all_mviews m WHERE m.owner = t.owner)
),
-- one row per foreign-key column, with the column it points at
fk AS (
    SELECT cc.owner, cc.table_name, cc.column_name,
           CASE WHEN rc.owner = cfg.owner THEN '' ELSE rc.owner || '.' END
               || rc.table_name || '.' || rc.column_name AS target
    FROM all_constraints c
    JOIN cfg ON cfg.owner = c.owner
    JOIN all_cons_columns cc ON cc.owner = c.owner AND cc.constraint_name = c.constraint_name
    JOIN all_cons_columns rc ON rc.owner = c.r_owner AND rc.constraint_name = c.r_constraint_name
                            AND rc.position = cc.position
    WHERE c.constraint_type = 'R'
),
pk AS (
    SELECT cc.owner, cc.table_name, cc.column_name
    FROM all_constraints c
    JOIN cfg ON cfg.owner = c.owner
    JOIN all_cons_columns cc ON cc.owner = c.owner AND cc.constraint_name = c.constraint_name
    WHERE c.constraint_type = 'P'
)
SELECT
    tbl.table_name AS "Table",
    col.column_name AS "Column",
    -- NUMBER(10,2) is written NUMBER(10.2): a comma would break CSV files saved without quoting
    CASE
        WHEN col.data_type IN ('VARCHAR2', 'NVARCHAR2', 'CHAR', 'NCHAR', 'RAW')
            THEN col.data_type || '(' || CASE WHEN col.data_type = 'RAW' THEN col.data_length ELSE col.char_length END || ')'
        WHEN col.data_type = 'NUMBER' AND col.data_precision IS NOT NULL
            THEN 'NUMBER(' || col.data_precision || CASE WHEN col.data_scale > 0 THEN '.' || col.data_scale END || ')'
        ELSE col.data_type
    END AS "Type",
    CASE WHEN pk.column_name IS NULL THEN 'NO' ELSE 'YES' END AS "Primary Key",
    CASE WHEN fk.column_name IS NULL THEN 'NO' ELSE 'YES' END AS "Foreign Key",
    -- Oracle treats empty text as NULL, so use a space; the app ignores it
    NVL(fk.target, ' ') AS "References"
FROM tbl
JOIN all_tab_columns col ON col.owner = tbl.owner AND col.table_name = tbl.table_name
LEFT JOIN pk ON pk.owner = tbl.owner AND pk.table_name = tbl.table_name AND pk.column_name = col.column_name
LEFT JOIN fk ON fk.owner = tbl.owner AND fk.table_name = tbl.table_name AND fk.column_name = col.column_name
ORDER BY tbl.table_name, col.column_id;
