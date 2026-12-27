"""Turn a schema into a Graphviz diagram."""

from __future__ import annotations

import logging
from html import escape

import graphviz

from .schema import Column, Reference, SchemaError, Table

# Keep in sync with the legend in frontend/src/Legend.jsx
COLOR_SELF = "#d9534f"  # self-reference
COLOR_PK = "#28a745"  # points at a primary key
COLOR_ID = "#ff8c00"  # id-like column that does not point at a primary key
COLOR_OTHER = "#2b6cb0"

LARGE_SCHEMA = 40  # switch to the force-directed engine above this many tables
FONT = "Helvetica"

log = logging.getLogger("erd")


def filter_tables(tables: list[Table], names: list[str] | None, include_neighbors: bool) -> list[Table]:
    if names is None:
        return tables
    selected = set(names)
    if include_neighbors:
        base = set(selected)
        for table in tables:
            for column in table.columns:
                for ref in column.refs:
                    if table.name in base:
                        selected.add(ref.table)
                    if ref.table in base:
                        selected.add(table.name)
    result = [t for t in tables if t.name in selected]
    if not result:
        raise SchemaError("No tables match the filter.")
    return result


def edge_color(table: Table, column: Column, ref: Reference, primary_keys: dict[str, set[str]]) -> str:
    if ref.table == table.name:
        return COLOR_SELF
    if ref.column in primary_keys.get(ref.table, set()):
        return COLOR_PK
    if "id" in column.name.lower():
        return COLOR_ID
    return COLOR_OTHER


def _table_label(table: Table) -> str:
    """HTML-like label: a header row, then one row per column with a port on each side."""
    rows = [
        '<TR><TD COLSPAN="3" BGCOLOR="#0b3b5a" CELLPADDING="8">'
        f'<FONT COLOR="#ffffff" POINT-SIZE="16"><B>{escape(table.name)}</B></FONT></TD></TR>'
    ]
    for i, column in enumerate(table.columns):
        keys = " ".join(k for k, on in (("PK", column.pk), ("FK", column.fk)) if on)
        name = escape(column.name)
        if column.pk:
            name = f"<B>{name}</B>"
        # Graphviz rejects empty <FONT> elements, so fall back to a space.
        rows.append(
            f'<TR><TD PORT="l{i}" ALIGN="LEFT"><FONT COLOR="#b34700" POINT-SIZE="10">{keys or " "}</FONT></TD>'
            f'<TD ALIGN="LEFT">{name}</TD>'
            f'<TD PORT="r{i}" ALIGN="LEFT"><FONT COLOR="#667f8f">{escape(column.type) or " "}</FONT></TD></TR>'
        )
    return (
        '<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" '
        f'COLOR="#0b3b5a" BGCOLOR="#ffffff">{"".join(rows)}</TABLE>>'
    )


def build_graph(
    tables: list[Table], mode: str = "full", dpi: int | None = None, engine: str | None = None
) -> graphviz.Digraph:
    full = mode == "full"
    engine = engine or ("sfdp" if len(tables) > LARGE_SCHEMA else "dot")
    dot = graphviz.Digraph(comment="ERD", engine=engine)
    dot.attr(
        "graph",
        rankdir="LR",
        overlap="false",
        splines="spline",
        nodesep="0.6" if full else "1.0",
        ranksep="1.2",
        pad="0.2",
        sep="+20",
    )
    if dpi:
        dot.attr("graph", dpi=str(dpi))

    if full:
        dot.attr("node", shape="plain", fontname=FONT, fontsize="13", fontcolor="#07263a")
    else:
        dot.attr(
            "node",
            shape="box",
            style="rounded,filled",
            fillcolor="#ffffff",
            color="#0b3b5a",
            penwidth="1.6",
            fontname=FONT,
            fontcolor="#07263a",
            fontsize="22",
            margin="0.6,0.4",
        )
    dot.attr("edge", fontname=FONT, fontsize="14", fontcolor="#08304b", arrowsize="0.8")

    node_ids = {t.name: f"t{i}" for i, t in enumerate(tables)}
    by_name = {t.name: t for t in tables}
    primary_keys = {t.name: {c.name for c in t.columns if c.pk} for t in tables}

    for table in tables:
        node_id = node_ids[table.name]
        label = _table_label(table) if full else f"<<B>{escape(table.name)}</B>>"
        dot.node(node_id, label=label, id=f"node-{node_id}")

    for table in tables:
        for i, column in enumerate(table.columns):
            for ref in column.refs:
                if ref.table not in node_ids:
                    continue
                color = edge_color(table, column, ref, primary_keys)
                attrs = {
                    "color": color,
                    "penwidth": "1.4" if color in (COLOR_SELF, COLOR_PK) else "1.0",
                    # crow's foot on the "many" (FK) end, bar on the "one" end
                    "dir": "both",
                    "arrowtail": "crow",
                    "arrowhead": "tee",
                }
                tail, head = node_ids[table.name], node_ids[ref.table]
                if full:
                    target = by_name[ref.table].columns
                    j = next((n for n, c in enumerate(target) if c.name == ref.column), None)
                    self_ref = ref.table == table.name
                    tail = f"{tail}:r{i}"
                    head = head if j is None else f"{head}:{'r' if self_ref else 'l'}{j}"
                    if engine == "dot":
                        tail += ":e"
                        if j is not None:
                            head += ":e" if self_ref else ":w"
                else:
                    attrs["label"] = f"<<B>{escape(column.name)}</B>>"
                dot.edge(tail, head, **attrs)
    return dot


def render(tables: list[Table], mode: str, fmt: str, dpi: int = 150) -> bytes:
    dpi = dpi if fmt == "png" else None
    graph = build_graph(tables, mode, dpi)
    try:
        return graph.pipe(format=fmt)
    except graphviz.CalledProcessError as exc:
        # Some Graphviz packages ship without the sfdp layout; dot always exists.
        if graph.engine != "dot" and b"no layout engine" in (exc.stderr or b""):
            log.warning("Graphviz has no %s layout, falling back to dot", graph.engine)
            return build_graph(tables, mode, dpi, engine="dot").pipe(format=fmt)
        raise
