import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# ربط مباشر بقالب قاعدة البيانات
DB_DIR = Path(__file__).resolve().parent.parent / "database"
sys.path.insert(0, str(DB_DIR))
import db_base  # noqa: E402

app = FastAPI(title="AI-System Base Engine", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
db_base.init_db()


class ItemIn(BaseModel):
    name: str
    category: str = "general"
    value: float = 0.0


@app.get("/health")
def health():
    return {"status": "ok", "db": str(db_base.DB_PATH)}


@app.get("/items")
def get_items(category: Optional[str] = None):
    return {"items": db_base.list_items(category=category)}


@app.post("/items", status_code=201)
def create_item(item: ItemIn):
    new_id = db_base.add_item(item.name, item.category, item.value)
    return {"id": new_id, **item.model_dump()}


@app.delete("/items/{item_id}")
def remove_item(item_id: int):
    if not db_base.delete_item(item_id):
        raise HTTPException(status_code=404, detail="Item not found")
    return {"deleted": item_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
