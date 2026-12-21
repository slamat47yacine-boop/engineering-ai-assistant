from pathlib import Path
import sqlite3
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from server.routes.expenses import router as expenses_router

app = FastAPI(title="Expense Tracker")

def init_db():
    schema = Path("db/schema.sql")
    if schema.exists():
        Path("db").mkdir(exist_ok=True)
        with sqlite3.connect("db/app.db") as conn:
            conn.executescript(schema.read_text(encoding="utf-8"))

@app.on_event("startup")
def on_startup():
    init_db()

app.include_router(expenses_router)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/pages", StaticFiles(directory="pages"), name="pages")

@app.get("/")
def root():
    return FileResponse("index.html")
