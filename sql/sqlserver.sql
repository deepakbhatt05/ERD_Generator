-- ERD Generator export for SQL Server / Azure SQL.
-- Reads table and column names only, never your data.
--
-- Easiest: run this in SSMS (F5), click the top-left corner of the result grid to select
-- everything, press Ctrl+Shift+C (Copy with Headers), and paste into the app.
-- Or right-click the grid > Save Results As > schema.csv and upload the file.
SET NOCOUNT ON;

SELECT
    CASE WHEN s.name = 'dbo' THEN t.name ELSE s.name + '.' + t.name END AS [Table],
    c.name AS [Column],
    TYPE_NAME(c.user_type_id) + CASE
        WHEN TYPE_NAME(c.user_type_id) IN ('char', 'varchar', 'nchar', 'nvarchar', 'binary', 'varbinary')
        THEN '(' + CASE WHEN c.max_length = -1 THEN 'max'
                        -- nchar/nvarchar lengths are stored in bytes
                        ELSE CAST(c.max_length / CASE WHEN TYPE_NAME(c.user_type_id) LIKE 'n%' THEN 2 ELSE 1 END
                                  AS varchar(10)) END + ')'
        ELSE '' END AS [Type],
    CASE WHEN pk.column_id IS NULL THEN 'NO' ELSE 'YES' END AS [Primary Key],
    CASE WHEN fk.parent_column_id IS NULL THEN 'NO' ELSE 'YES' END AS [Foreign Key],
    ISNULL(fk.target, '') AS [References]
FROM sys.tables t
JOIN sys.schemas s ON s.schema_id = t.schema_id
JOIN sys.columns c ON c.object_id = t.object_id
LEFT JOIN (
    SELECT ic.object_id, ic.column_id
    FROM sys.indexes i
    JOIN sys.index_columns ic ON ic.object_id = i.object_id AND ic.index_id = i.index_id
    WHERE i.is_primary_key = 1
) pk ON pk.object_id = c.object_id AND pk.column_id = c.column_id
LEFT JOIN (
    SELECT fkc.parent_object_id, fkc.parent_column_id,
           CASE WHEN rs.name = 'dbo' THEN rt.name ELSE rs.name + '.' + rt.name END + '.' + rc.name AS target
    FROM sys.foreign_key_columns fkc
    JOIN sys.tables rt ON rt.object_id = fkc.referenced_object_id
    JOIN sys.schemas rs ON rs.schema_id = rt.schema_id
    JOIN sys.columns rc ON rc.object_id = fkc.referenced_object_id AND rc.column_id = fkc.referenced_column_id
) fk ON fk.parent_object_id = c.object_id AND fk.parent_column_id = c.column_id
WHERE t.is_ms_shipped = 0
ORDER BY [Table], c.column_id;
