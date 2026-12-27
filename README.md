# ERD Generator

Turn a CSV export of your database schema into a clean, readable Entity Relationship Diagram.
It runs on your own machine, so your schema is never sent to a third-party service.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

![ERD Generator showing the sample e-commerce schema](docs/screenshot.png)

## Features

- Tables with columns, types and PK/FK markers
- Crow's-foot edges that attach to the exact columns, colored by kind of relationship
- Automatic layout with Graphviz, including large schemas
- Pan and zoom, table search and filtering, "include related tables"
- Drag tables to rearrange them (lines follow), with a one-click **Reset layout**
- Names-only view for a high-level picture
- Export to SVG, PNG or PDF
- Built-in help to get your schema from SQL Server, Oracle, PostgreSQL or MySQL: copy a query, run it, paste the results

## Quick start with Docker

```sh
docker build -t erd-generator .
docker run --rm -p 127.0.0.1:8000:8000 erd-generator
```

Open <http://localhost:8000> and click **Load sample**.

## Run without Docker

You need Python 3.10+, Node 20.19+ or 22.12+, and [Graphviz](https://graphviz.org/download/)
(`brew install graphviz`, `sudo apt install graphviz`, or `winget install graphviz`).
Schemas over 40 tables use the `sfdp` layout; if your Graphviz lacks it (on newer Ubuntu it is the
`libgvplugin-neato-layout8` package) the app falls back to the standard layout.

```sh
# terminal 1: API on port 8000
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# terminal 2: UI on http://localhost:5173
cd frontend
npm install
npm run dev
```

## Get your schema from your database

**Easiest:** open the app and use the **Get your schema** panel. Pick your database, click **Copy query**,
run it in your usual tool (SSMS, SQL Developer, pgAdmin, MySQL Workbench), copy the whole result grid
with headers, and paste it into the box. No file needed.

The queries are in [sql/](sql/), if you prefer to run them yourself or from a terminal:

| Database | Script | From a terminal or as a file |
| --- | --- | --- |
| SQL Server / Azure SQL | [sql/sqlserver.sql](sql/sqlserver.sql) | In SSMS: right-click the grid > **Save Results As** > `schema.csv` |
| Oracle 11g+ | [sql/oracle.sql](sql/oracle.sql) | In SQL Developer: right-click the results > **Export** > CSV. Exports your own schema; the top of the script says how to pick another |
| PostgreSQL | [sql/postgres.sql](sql/postgres.sql) | `psql --csv -d YOUR_DB -f sql/postgres.sql > schema.csv` |
| MySQL / MariaDB | [sql/mysql.sql](sql/mysql.sql) | `mysql --batch -u USER -p YOUR_DB < sql/mysql.sql > schema.tsv` |

The scripts only read system catalogs. They export table, column and type names, never row data.

## CSV format

One row per column. See [samples/ecommerce.csv](samples/ecommerce.csv).

| Header | Required | Value |
| --- | --- | --- |
| `Table` | yes | `orders` or `sales.orders` |
| `Column` | yes | `customer_id` |
| `Type` | no | `int` |
| `Primary Key` | no | `YES` / `NO` |
| `Foreign Key` | no | `YES` / `NO` (inferred from `References` when the header is absent) |
| `References` | no | `customers.id` or `sales.customers.id` |

Headers are case-insensitive, and common variants such as `table_name`, `data_type`, `is_pk`,
`referenced_table` and `referenced_column` work too. Comma, semicolon and tab delimiters are accepted,
which is why results copied straight from a database tool can be pasted in.
For a column with several foreign keys, repeat the row with each reference.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `ERD_CORS_ORIGINS` | empty | Comma-separated origins, only if the UI is hosted separately from the API |
| `ERD_STATIC_DIR` | `frontend/dist` | Built UI served by the API |

The app has no authentication. Keep it on your own machine or behind your own access control.

## Roadmap

- Connect to a database directly, without a CSV step
- Mermaid and DBML export

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
