"""HTTP API. Serves the built frontend too, when present."""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Literal

import graphviz
from fastapi import FastAPI, File, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .render import filter_tables, render
from .schema import MAX_TABLES, SchemaError, Table, parse_csv

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MEDIA_TYPES = {"svg": "image/svg+xml", "png": "image/png", "pdf": "application/pdf"}

log = logging.getLogger("erd")
app = FastAPI(title="ERD Generator")

origins = [o.strip() for o in os.getenv("ERD_CORS_ORIGINS", "").split(",") if o.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])


class RenderRequest(BaseModel):
    tables: list[Table] = Field(min_length=1, max_length=MAX_TABLES)
    mode: Literal["full", "compact"] = "full"
    format: Literal["svg", "png", "pdf"] = "svg"
    filter: list[str] | None = None
    include_neighbors: bool = False
    download: bool = False
    filename: str = "erd"
    dpi: int = Field(default=150, ge=72, le=300)


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


@app.exception_handler(SchemaError)
async def schema_error(_: Request, exc: SchemaError):
    return error(400, str(exc))


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    where = ".".join(str(p) for p in first["loc"])
    return error(400, f"Invalid request: {where}: {first['msg']}")


@app.exception_handler(graphviz.ExecutableNotFound)
async def graphviz_missing(_: Request, exc: graphviz.ExecutableNotFound):
    log.error("Graphviz is not installed: %s", exc)
    return error(500, "Graphviz is not installed on the server. See the README.")


@app.exception_handler(Exception)
async def unexpected_error(_: Request, exc: Exception):
    log.error("Unhandled error", exc_info=exc)
    return error(500, "Something went wrong. Check the server log.")


def safe_filename(name: str, fmt: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")[:80]
    stem = stem.removesuffix(f".{fmt}")
    return f"{stem or 'erd'}.{fmt}"


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/parse")
def parse(file: UploadFile = File(...)):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        return error(413, "File is larger than 10 MB.")
    return {"tables": parse_csv(data)}


# A plain "def" so FastAPI runs the Graphviz call in a worker thread.
@app.post("/api/render")
def render_diagram(req: RenderRequest):
    tables = filter_tables(req.tables, req.filter, req.include_neighbors)
    content = render(tables, req.mode, req.format, req.dpi)
    headers = {}
    if req.download:
        headers["Content-Disposition"] = f'attachment; filename="{safe_filename(req.filename, req.format)}"'
    return Response(content, media_type=MEDIA_TYPES[req.format], headers=headers)


static_dir = Path(os.getenv("ERD_STATIC_DIR", Path(__file__).resolve().parents[2] / "frontend" / "dist"))
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
