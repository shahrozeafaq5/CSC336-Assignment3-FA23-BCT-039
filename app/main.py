"""Task tracker with PostgreSQL in deployment and SQLite for local previews."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="Campus Task Tracker")
LOCAL_DB = os.getenv("LOCAL_SQLITE")


@contextmanager
def connection():
    if LOCAL_DB:
        db = sqlite3.connect(LOCAL_DB)
    else:
        import psycopg
        db = psycopg.connect(host=os.environ["DB_HOST"], dbname="tasks",
                             user="tasks", password=os.environ["DB_PASSWORD"])
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def query(sql, params=(), fetch=False):
    with connection() as db:
        cursor = db.cursor()
        cursor.execute(sql.replace("%s", "?") if LOCAL_DB else sql, params)
        return cursor.fetchall() if fetch else None


def init_db():
    identity = "INTEGER PRIMARY KEY" if LOCAL_DB else "SERIAL PRIMARY KEY"
    query(f"CREATE TABLE IF NOT EXISTS tasks (id {identity}, "
          "title VARCHAR(120) NOT NULL)")


class Task(BaseModel):
    title: str


@app.get("/", response_class=HTMLResponse)
def home():
    return Path(__file__).with_name("index.html").read_text(encoding="utf-8")


@app.get("/health")
def health():
    try:
        init_db()
        query("SELECT 1", fetch=True)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "database": "sqlite-local" if LOCAL_DB else "postgresql"}


@app.get("/api/tasks")
def list_tasks():
    init_db()
    return [{"id": row[0], "title": row[1]} for row in
            query("SELECT id, title FROM tasks ORDER BY id", fetch=True)]


@app.post("/api/tasks", status_code=201)
def create_task(task: Task):
    title = task.title.strip()
    if not 1 <= len(title) <= 120:
        raise HTTPException(status_code=400, detail="Enter 1–120 characters")
    init_db()
    query("INSERT INTO tasks (title) VALUES (%s)", (title,))
    return {"message": "Task added"}


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    init_db()
    query("DELETE FROM tasks WHERE id = %s", (task_id,))
    return {"message": "Task removed"}
