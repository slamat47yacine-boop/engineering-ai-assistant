import sqlite3
from pathlib import Path
from typing import Any, List, Optional, Tuple

DB_PATH = Path(__file__).resolve().parent / "app.db"


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                value REAL DEFAULT 0.0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def add_item(name: str, category: str = "general", value: float = 0.0, db_path: Path = DB_PATH) -> int:
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO items (name, category, value) VALUES (?, ?, ?)",
            (name, category, value),
        )
        conn.commit()
        return cur.lastrowid


def list_items(category: Optional[str] = None, db_path: Path = DB_PATH) -> List[dict]:
    with get_conn(db_path) as conn:
        if category:
            rows = conn.execute(
                "SELECT * FROM items WHERE category = ? ORDER BY id DESC", (category,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM items ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]


def delete_item(item_id: int, db_path: Path = DB_PATH) -> bool:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
        return cur.rowcount > 0


if __name__ == "__main__":
    init_db()
    new_id = add_item("Test Sensor", "hardware", 42.5)
    print(f"DB ready at: {DB_PATH}")
    print(f"Inserted ID: {new_id}")
    print("Rows:", list_items())
