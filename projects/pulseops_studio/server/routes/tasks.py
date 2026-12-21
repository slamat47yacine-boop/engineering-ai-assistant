from fastapi import APIRouter, HTTPException
import sqlite3
from server.models import TasksCreate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])
DB_PATH = "db/app.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@router.get("")
def list_tasks(limit: int = 100):
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM tasks LIMIT ?", (limit,)).fetchall()
        return {"ok": True, "data": [dict(r) for r in rows]}

@router.post("")
def create_tasks(item: TasksCreate):
    data = item.model_dump(exclude_none=True)
    cols = ", ".join(data.keys())
    qs = ", ".join("?" for _ in data)
    with get_conn() as conn:
        cur = conn.execute(f"INSERT INTO tasks ({cols}) VALUES ({qs})", tuple(data.values()))
        conn.commit()
        return {"ok": True, "data": {"id": cur.lastrowid, **data}}

@router.delete("/{item_id}")
def delete_tasks(item_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (item_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Not found")
        return {"ok": True, "data": {"deleted": item_id}}
