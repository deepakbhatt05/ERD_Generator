from pathlib import Path

import graphviz
import pytest
from fastapi.testclient import TestClient

from app import main
from app.render import COLOR_ID, COLOR_OTHER, COLOR_PK, COLOR_SELF, build_graph, filter_tables
from app.schema import SchemaError, parse_csv

SAMPLE = (Path(__file__).resolve().parents[2] / "samples" / "ecommerce.csv").read_bytes()
client = TestClient(main.app, raise_server_exceptions=False)


def by_name(tables):
    return {t.name: t for t in tables}


def payload(data=SAMPLE, **extra):
    return {"tables": [t.model_dump() for t in parse_csv(data)], **extra}


def test_sample_parses():
    tables = by_name(parse_csv(SAMPLE))
    assert len(tables) == 8
    assert [c.name for c in tables["order_items"].columns if c.pk] == ["order_id", "product_id"]


def test_header_aliases_booleans_and_delimiters():
    data = (
        b"TABLE_NAME;Column_Name;data_type;is_pk;referenced_table;referenced_column\n"
        b"b;a_id;int;1;a;id\na;id;int;true;NULL;NULL\n"
    )
    tables = by_name(parse_csv(data))
    assert tables["a"].columns[0].pk and not tables["a"].columns[0].fk
    column = tables["b"].columns[0]
    assert column.pk and column.fk and column.refs[0].table == "a"


def test_utf16_and_case_insensitive_flags():
    data = "Table,Column,Foreign Key,References\nb,a_id,yes,A.id\na,id,no,\n".encode("utf-16")
    assert by_name(parse_csv(data))["b"].columns[0].refs[0].table == "a"


def test_schema_qualified_references():
    data = b"Table,Column,Foreign Key,References\ndbo.items,order_id,YES,dbo.orders.id\ndbo.orders,id,NO,\n"
    ref = by_name(parse_csv(data))["dbo.items"].columns[0].refs[0]
    assert (ref.table, ref.column) == ("dbo.orders", "id")


def test_does_not_link_across_schemas():
    data = b"Table,Column,References\na,x,dbo.orders.id\nsales.orders,id,\n"
    assert by_name(parse_csv(data))["a"].columns[0].refs[0].table == "dbo.orders"


@pytest.mark.parametrize("data", [b"", b"foo,bar\n1,2\n", b"Table,Column\n", b"\xff\x00\xfe\x81"])
def test_bad_input(data):
    with pytest.raises(SchemaError):
        parse_csv(data)


def test_edge_colors():
    data = (
        b"Table,Column,Primary Key,References\n"
        b"a,id,YES,\na,code,NO,\nb,self_id,NO,b.self_id\nb,a_ref,NO,a.id\nb,a_id,NO,a.code\nb,x,NO,a.code\n"
    )
    source = build_graph(parse_csv(data)).source
    for color in (COLOR_SELF, COLOR_PK, COLOR_ID, COLOR_OTHER):
        assert f'color="{color}"' in source


def test_filter_and_neighbors():
    tables = parse_csv(SAMPLE)
    assert set(by_name(filter_tables(tables, ["products"], False))) == {"products"}
    assert set(by_name(filter_tables(tables, ["products"], True))) == {"products", "categories", "order_items"}
    with pytest.raises(SchemaError):
        filter_tables(tables, ["nope"], True)


def test_labels_are_escaped_once():
    data = b'Table,Column,References\n"a<b>&""c",id,\nz,"q""x",\nz,r,"a<b>&""c.id"\n'
    for mode in ("full", "compact"):
        response = client.post("/api/render", json=payload(data, mode=mode))
        assert response.status_code == 200, response.text
        assert "<b>" not in response.text
        assert "\\" not in response.text.split("<svg", 1)[1]


def test_parse_endpoint():
    response = client.post("/api/parse", files={"file": ("s.csv", SAMPLE, "text/csv")})
    assert response.status_code == 200
    assert len(response.json()["tables"]) == 8
    response = client.post("/api/parse", files={"file": ("s.csv", b"a,b\n1,2\n", "text/csv")})
    assert response.status_code == 400
    assert "Table" in response.json()["error"]


@pytest.mark.parametrize("fmt,magic", [("svg", b"<?xml"), ("png", b"\x89PNG"), ("pdf", b"%PDF")])
@pytest.mark.parametrize("mode", ["full", "compact"])
def test_render_formats(fmt, magic, mode):
    response = client.post("/api/render", json=payload(format=fmt, mode=mode))
    assert response.status_code == 200, response.text
    assert response.content.startswith(magic)


def test_large_schema_renders():
    rows = "".join(f"t{i},id,YES,\nt{i},p,NO,t{i // 2}.id\n" for i in range(60))
    data = ("Table,Column,Primary Key,References\n" + rows).encode()
    assert client.post("/api/render", json=payload(data)).status_code == 200


def test_falls_back_to_dot_when_sfdp_is_missing(monkeypatch):
    real_pipe = graphviz.Digraph.pipe

    def pipe(self, *args, **kwargs):
        if self.engine == "sfdp":
            raise graphviz.CalledProcessError(1, ["dot"], stderr=b'There is no layout engine support for "sfdp"')
        return real_pipe(self, *args, **kwargs)

    monkeypatch.setattr(graphviz.Digraph, "pipe", pipe)
    rows = "".join(f"t{i},id,YES,\nt{i},p,NO,t{i // 2}.id\n" for i in range(60))
    response = client.post("/api/render", json=payload(("Table,Column,Primary Key,References\n" + rows).encode()))
    assert response.status_code == 200
    assert response.content.startswith(b"<?xml")


def test_download_filename_is_sanitized():
    response = client.post("/api/render", json=payload(download=True, filename='../a"\r\nX: y'))
    assert response.headers["content-disposition"] == 'attachment; filename="a_X_y.svg"'


def test_errors_hide_details(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(main, "render", boom)
    response = client.post("/api/render", json=payload())
    assert response.status_code == 500
    assert "secret" not in response.text and "Traceback" not in response.text


def test_oracle_style_paste():
    # SQL Developer copy-with-headers: tab separated, CRLF, uppercase names, "(null)", one-space References
    rows = [
        ("Table", "Column", "Type", "Primary Key", "Foreign Key", "References"),
        ("CUSTOMERS", "ID", "NUMBER(10)", "YES", "NO", " "),
        ("ORDERS", "ID", "NUMBER(10)", "YES", "NO", "(null)"),
        ("ORDERS", "CUSTOMER_ID", "NUMBER(10)", "NO", "YES", "CUSTOMERS.ID"),
        ("ORDERS", "TOTAL", "NUMBER(10.2)", "NO", "NO", " "),
        ("ORDERS", "REGION_ID", "NUMBER(10)", "NO", "YES", "REF.REGIONS.ID"),
    ]
    data = "\r\n".join("\t".join(r) for r in rows).encode()
    tables = by_name(parse_csv(data))
    orders = {c.name: c for c in tables["ORDERS"].columns}
    assert orders["ID"].pk and not orders["ID"].fk and orders["ID"].refs == []
    assert orders["TOTAL"].type == "NUMBER(10.2)"
    assert [(r.table, r.column) for r in orders["CUSTOMER_ID"].refs] == [("CUSTOMERS", "ID")]
    # a table outside the exported schema keeps its owner prefix and simply draws no edge
    assert [(r.table, r.column) for r in orders["REGION_ID"].refs] == [("REF.REGIONS", "ID")]
    response = client.post("/api/render", json={"tables": [t.model_dump() for t in tables.values()]})
    assert response.status_code == 200
