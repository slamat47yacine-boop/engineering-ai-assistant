from fastapi import APIRouter, HTTPException
import sqlite3
from server.models import ClientsCreate

router = APIRouter(prefix="/api/clients", tags=["clients"])
DB_PATH = "db/app.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@router.get("")
def list_clients(limit: int = 100):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM clients LIMIT ?", (limit,)).fetchall()
        return {"ok": True, "data": [dict(r) for r in rows]}

@router.post("")
def create_clients(item: ClientsCreate):
    data = item.model_dump(exclude_none=True)
    cols = ", ".join(data.keys())
    qs = ", ".join("?" for _ in data)
    with get_conn() as conn:
        cur = conn.execute(f"INSERT INTO clients ({cols}) VALUES ({qs})", tuple(data.values()))
        conn.commit()
        return {"ok": True, "data": {"id": cur.lastrowid, **data}}

@router.delete("/{item_id}")
def delete_clients(item_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM clients WHERE id = ?", (item_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Not found")
        return {"ok": True, "data": {"deleted": item_id}}
