"""Generate SQLite schema, Pydantic models, and FastAPI CRUD routes from define DB."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List
from orders.bridge.builtins import SQLITE_TYPES, PY_TYPES

@dataclass
class ColSpec:
    name: str
    dtype: str
    pk: bool = False
    auto: bool = False
    not_null: bool = False
    unique: bool = False

@dataclass
class TableSpec:
    name: str
    cols: List[ColSpec] = field(default_factory=list)

def parse_db_lines(lines: List[str]) -> List[TableSpec]:
    tables: List[TableSpec] = []
    cur: TableSpec | None = None
    for raw in lines:
        parts = raw.split()
        if not parts:
            continue
        if parts[0] == "table" and len(parts) >= 2:
            cur = TableSpec(name=parts[1])
            tables.append(cur)
        elif parts[0] == "end":
            cur = None
        elif parts[0] == "col" and cur is not None and len(parts) >= 3:
            mods = parts[3:]
            cur.cols.append(ColSpec(
                name=parts[1],
                dtype=parts[2],
                pk="pk" in mods,
                auto="auto" in mods,
                not_null=("not" in mods and "null" in mods),
                unique="unique" in mods,
            ))
    return tables

def generate_db_files(db_lines: List[str]) -> Dict[str, str]:
    tables = parse_db_lines(db_lines)
    files: Dict[str, str] = {}

    # 1. db/schema.sql
    sql = ["PRAGMA foreign_keys = ON;", ""]
    for t in tables:
        sql.append(f"CREATE TABLE IF NOT EXISTS {t.name} (")
        col_defs = []
        for c in t.cols:
            d = f"  {c.name} {SQLITE_TYPES.get(c.dtype, 'TEXT')}"
            if c.pk:
                d += " PRIMARY KEY"
            if c.auto and c.dtype == "int":
                d += " AUTOINCREMENT"
            if c.not_null:
                d += " NOT NULL"
            if c.unique:
                d += " UNIQUE"
            col_defs.append(d)
        sql.append(",\n".join(col_defs))
        sql.append(");\n")
    files["db/schema.sql"] = "\n".join(sql)

    # 2. server/models.py
    models = ["from pydantic import BaseModel", "from typing import Optional", ""]
    for t in tables:
        cls = t.name.capitalize()
        models.append(f"class {cls}Create(BaseModel):")
        fields = [c for c in t.cols if not (c.pk and c.auto)]
        if not fields:
            models.append("    pass")
        else:
            for c in fields:
                py_t = PY_TYPES.get(c.dtype, "str")
                opt = "" if c.not_null else "Optional["
                end = "" if c.not_null else "] = None"
                models.append(f"    {c.name}: {opt}{py_t}{end}")
        models.append("")
    files["server/models.py"] = "\n".join(models)

    # 3. server/routes/<table>.py
    for t in tables:
        cls = t.name.capitalize()
        route = f'''from fastapi import APIRouter, HTTPException
import sqlite3
from server.models import {cls}Create

router = APIRouter(prefix="/api/{t.name}", tags=["{t.name}"])
DB_PATH = "db/app.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@router.get("")
def list_{t.name}(limit: int = 100):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM {t.name} LIMIT ?", (limit,)).fetchall()
        return {{"ok": True, "data": [dict(r) for r in rows]}}

@router.post("")
def create_{t.name}(item: {cls}Create):
    data = item.model_dump(exclude_none=True)
    cols = ", ".join(data.keys())
    qs = ", ".join("?" for _ in data)
    with get_conn() as conn:
        cur = conn.execute(f"INSERT INTO {t.name} ({{cols}}) VALUES ({{qs}})", tuple(data.values()))
        conn.commit()
        return {{"ok": True, "data": {{"id": cur.lastrowid, **data}}}}

@router.delete("/{{item_id}}")
def delete_{t.name}(item_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM {t.name} WHERE id = ?", (item_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Not found")
        return {{"ok": True, "data": {{"deleted": item_id}}}}
'''
        files[f"server/routes/{t.name}.py"] = route

    return files
