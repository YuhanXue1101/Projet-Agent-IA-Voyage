import os
import sqlite3
from contextlib import closing

from .models import State


def connect():
    return sqlite3.connect(os.getenv("TRAVEL_DB", "travel.sqlite3"))


def save(state: State) -> int:
    with closing(connect()) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        return db.execute(
            "INSERT INTO runs(payload) VALUES (?)", (state.model_dump_json(),)
        ).lastrowid


def load(run_id: int) -> State:
    with closing(connect()) as db:
        row = db.execute("SELECT payload FROM runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise KeyError(run_id)
        return State.model_validate_json(row[0])
