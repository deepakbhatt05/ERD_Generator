"""CSV parsing and the schema model. No web or Graphviz code here."""

from __future__ import annotations

import csv
import io
import re

from pydantic import BaseModel, Field

MAX_TABLES = 2000
MAX_COLUMNS = 30000

HEADER_ALIASES = {
    "table": ("table", "table_name", "tablename"),
    "column": ("column", "column_name", "columnname"),
    "type": ("type", "data_type", "datatype", "column_type"),
    "pk": ("primary key", "primary_key", "primarykey", "is_pk", "is_primary_key", "pk"),
    "fk": ("foreign key", "foreign_key", "foreignkey", "is_fk", "is_foreign_key", "fk"),
    "references": ("references", "reference", "foreign_key_references"),
    "ref_table": ("referenced_table", "referenced_table_name", "ref_table"),
    "ref_col": ("referenced_column", "referenced_column_name", "ref_column"),
}
TRUE_VALUES = {"yes", "y", "true", "t", "1"}
# Control characters are not valid in SVG/XML.
CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]+")

EXPECTED = (
    "Expected a header row with at least 'Table' and 'Column'. "
    "Optional: 'Type', 'Primary Key', 'Foreign Key', 'References' (as table.column)."
)


class SchemaError(ValueError):
    """A problem with the user's input. The message is safe to show."""


class Reference(BaseModel):
    table: str
    column: str = ""


class Column(BaseModel):
    name: str
    type: str = ""
    pk: bool = False
    fk: bool = False
    refs: list[Reference] = Field(default_factory=list, max_length=50)


class Table(BaseModel):
    name: str
    columns: list[Column] = Field(default_factory=list, max_length=MAX_COLUMNS)


def _decode(data: bytes) -> str:
    # SSMS and PowerShell often save UTF-16.
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        encoding = "utf-16"
    else:
        encoding = "utf-8-sig"
    try:
        return data.decode(encoding)
    except UnicodeDecodeError as exc:
        raise SchemaError("The file is not UTF-8 or UTF-16 text. Save it as a UTF-8 CSV.") from exc


def _clean(value: str | None) -> str:
    text = CONTROL_CHARS.sub(" ", value or "").strip()
    return "" if text.upper() in ("NULL", "(NULL)") else text


def parse_csv(data: bytes) -> list[Table]:
    lines = [ln for ln in _decode(data).splitlines(keepends=True) if not ln.lstrip().startswith("#")]
    header_line = next((ln for ln in lines if ln.strip()), "")
    if not header_line:
        raise SchemaError(f"The file is empty. {EXPECTED}")
    delimiter = max(",;\t", key=header_line.count)

    try:
        rows = [r for r in csv.reader(io.StringIO("".join(lines)), delimiter=delimiter) if any(r)]
    except csv.Error as exc:
        raise SchemaError(f"Could not read the CSV: {exc}") from exc

    headers = [h.strip().lower() for h in rows[0]]
    index: dict[str, int] = {}
    for field, aliases in HEADER_ALIASES.items():
        for alias in aliases:
            if alias in headers:
                index[field] = headers.index(alias)
                break
    missing = [name for name in ("table", "column") if name not in index]
    if missing:
        raise SchemaError(f"Missing column(s): {', '.join(missing)}. {EXPECTED}")

    def get(row: list[str], field: str) -> str:
        i = index.get(field)
        return _clean(row[i]) if i is not None and i < len(row) else ""

    tables: dict[str, dict[str, Column]] = {}
    column_count = 0
    for row in rows[1:]:
        table_name, column_name = get(row, "table"), get(row, "column")
        if not table_name or not column_name:
            continue
        columns = tables.setdefault(table_name, {})
        column = columns.get(column_name)
        if column is None:
            column = columns[column_name] = Column(name=column_name, type=get(row, "type"))
            column_count += 1
            if len(tables) > MAX_TABLES or column_count > MAX_COLUMNS:
                raise SchemaError(f"Schema too large (limit {MAX_TABLES} tables, {MAX_COLUMNS} columns).")

        ref_table, ref_col = get(row, "ref_table"), get(row, "ref_col")
        if not ref_table:
            ref = get(row, "references")
            # rsplit keeps schema-qualified names: dbo.orders.id -> (dbo.orders, id)
            ref_table, _, ref_col = ref.rpartition(".") if "." in ref else (ref, "", "")

        column.pk = column.pk or get(row, "pk").lower() in TRUE_VALUES
        fk_flag = get(row, "fk").lower()
        # With no Foreign Key column, a reference alone marks the column as a FK.
        is_fk = fk_flag in TRUE_VALUES or ("fk" not in index and bool(ref_table))
        column.fk = column.fk or is_fk
        if is_fk and ref_table and len(column.refs) < 50:
            reference = Reference(table=ref_table, column=ref_col)
            if reference not in column.refs:
                column.refs.append(reference)

    if not tables:
        raise SchemaError(f"No table rows found. {EXPECTED}")

    result = [Table(name=name, columns=list(cols.values())) for name, cols in tables.items()]
    _resolve_references(result)
    return result


def _resolve_references(tables: list[Table]) -> None:
    """Match reference names to table names despite case or schema prefix differences."""
    exact = {t.name for t in tables}
    lower = {t.name.lower(): t.name for t in tables}
    short: dict[str, list[str]] = {}
    for t in tables:
        short.setdefault(t.name.rsplit(".", 1)[-1].lower(), []).append(t.name)

    for table in tables:
        for column in table.columns:
            for ref in column.refs:
                if ref.table in exact:
                    continue
                if ref.table.lower() in lower:
                    ref.table = lower[ref.table.lower()]
                    continue
                matches = short.get(ref.table.rsplit(".", 1)[-1].lower(), [])
                # Only fall back when one side is unqualified, never dbo.x -> sales.x.
                if len(matches) == 1 and ("." not in ref.table or "." not in matches[0]):
                    ref.table = matches[0]
