import sqlite3
from pathlib import Path
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS roommates (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, color TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS stays (
 id INTEGER PRIMARY KEY, roommate_id INTEGER NOT NULL REFERENCES roommates(id) ON DELETE CASCADE,
 start TEXT NOT NULL, finish TEXT, CHECK (finish IS NULL OR finish >= start)
);
CREATE TABLE IF NOT EXISTS bills (
 id INTEGER PRIMARY KEY, type TEXT NOT NULL CHECK(type IN ('electricity','water')),
 amount_cents INTEGER NOT NULL CHECK(amount_cents > 0), start TEXT NOT NULL, finish TEXT NOT NULL,
 note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CHECK(finish >= start)
);
CREATE TABLE IF NOT EXISTS allocations (
 id INTEGER PRIMARY KEY AUTOINCREMENT, bill_id INTEGER NOT NULL REFERENCES bills(id) ON DELETE CASCADE,
 roommate_id INTEGER REFERENCES roommates(id) ON DELETE SET NULL,
 name TEXT NOT NULL, color TEXT NOT NULL, days INTEGER NOT NULL,
 amount_cents INTEGER NOT NULL CHECK(amount_cents >= 0), paid_at TEXT,
 UNIQUE(bill_id, roommate_id)
);
CREATE INDEX IF NOT EXISTS allocations_bill ON allocations(bill_id);
CREATE INDEX IF NOT EXISTS stays_roommate ON stays(roommate_id);
"""


def get_db():
    if current_app.config["ACCOUNT_MODE"]:
        if "db" not in g:
            raise RuntimeError("Account data requires an authenticated request transaction.")
        return g.db
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=15)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def init_db(app):
    if app.config["ACCOUNT_MODE"]:
        return
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    with app.app_context():
        get_db().executescript(SCHEMA)


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def roommates_data():
    db = get_db()
    result = []
    for row in db.execute("SELECT id, name, color, created_at FROM roommates ORDER BY id"):
        roommate = dict(row)
        stays = db.execute("SELECT start, finish FROM stays WHERE roommate_id=? ORDER BY start", (row["id"],))
        roommate["stays"] = [{"start": str(stay["start"]),
                              "finish": str(stay["finish"]) if stay["finish"] else None} for stay in stays]
        result.append(roommate)
    return result
