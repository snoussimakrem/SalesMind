import json
import os
import sqlite3
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict
from pydantic import Field as Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def service(name, title, intro, color, action, sample):
    app = FastAPI(title=name)

    @app.get("/")
    def index():
        return FileResponse(Path(__file__).with_name("ui.html"))

    @app.get("/config")
    def config():
        return dict(
            name=name,
            title=title,
            intro=intro,
            color=color,
            action=action,
            sample=sample,
        )

    return app


def db():
    con = sqlite3.connect(os.getenv("STORE", "demo.sqlite"))
    con.execute(
        "CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, body TEXT, approved INTEGER DEFAULT 0, created TEXT DEFAULT CURRENT_TIMESTAMP)"
    )
    return con


def save(body):
    key = uuid.uuid4().hex
    with db() as con:
        con.execute("INSERT INTO records(id,body) VALUES(?,?)", (key, json.dumps(body)))
    return key


def approve_record(key):
    with db() as con:
        row = con.execute(
            "UPDATE records SET approved=1 WHERE id=? AND approved=0 RETURNING body",
            (key,),
        ).fetchone()
        if not row:
            raise HTTPException(409, "Unknown or previously approved record")
    return json.loads(row[0])
