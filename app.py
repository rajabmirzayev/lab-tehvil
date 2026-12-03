"""Lab təhvil xidməti — PaaS (Render) və IaaS (EC2) üçün eyni kod."""
import os
import socket
import sqlite3
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False
DB = os.environ.get("DB_PATH", "submissions.db")
PLATFORM = os.environ.get("PLATFORM", "local")


def db():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS submissions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student TEXT NOT NULL, lab INTEGER NOT NULL,
        link TEXT NOT NULL, created TEXT NOT NULL)""")
    return con


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/info")
def info():
    return {"platform": PLATFORM, "host": socket.gethostname(),
            "pid": os.getpid(), "db": DB}


@app.post("/api/submissions")
def create():
    d = request.get_json(silent=True) or {}
    student, lab, link = d.get("student"), d.get("lab"), d.get("link")
    if not student or not isinstance(lab, int) or not 1 <= lab <= 15 \
            or not str(link).startswith("https://"):
        return {"error": "student, lab (1-15), link (https://) tələb olunur"}, 400
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db() as con:
        cur = con.execute(
            "INSERT INTO submissions(student, lab, link, created) VALUES (?,?,?,?)",
            (student, lab, link, now))
    return {"id": cur.lastrowid, "student": student, "lab": lab,
            "link": link, "created": now}, 201


@app.get("/api/submissions")
def list_all():
    with db() as con:
        rows = con.execute(
            "SELECT id, student, lab, link, created FROM submissions ORDER BY id"
        ).fetchall()
    keys = ("id", "student", "lab", "link", "created")
    return jsonify([dict(zip(keys, r)) for r in rows])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
