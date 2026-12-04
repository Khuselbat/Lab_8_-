"""SQLite холболт ба анхны өгөгдөл."""
import sqlite3
from pathlib import Path

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = Path(__file__).with_name("schema.sql")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed=False):
    db = get_db()
    db.executescript(SCHEMA.read_text(encoding="utf-8"))
    if seed:
        seed_demo_data(db)
    db.commit()


def seed_demo_data(db):
    """Демо хэрэглэгч, сэдэв. Нууц үгийг hash болгож хадгална."""
    users = [
        ("Б.Тэмүүлэн", "temuulen@must.edu.mn", "Student#2026", "student"),
        ("Д.Наран", "naran@must.edu.mn", "Student#2026", "student"),
        ("Г.Болд", "bold@must.edu.mn", "Student#2026", "student"),
        ("Др. С.Ганбат", "ganbat@must.edu.mn", "Teacher#2026", "teacher"),
        ("Др. Э.Оюун", "oyun@must.edu.mn", "Teacher#2026", "teacher"),
    ]
    for name, email, pwd, role in users:
        db.execute(
            "INSERT OR IGNORE INTO users (name, email, password_hash, role) "
            "VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(pwd), role),
        )
    ganbat = db.execute(
        "SELECT user_id FROM users WHERE email = ?", ("ganbat@must.edu.mn",)
    ).fetchone()["user_id"]
    oyun = db.execute(
        "SELECT user_id FROM users WHERE email = ?", ("oyun@must.edu.mn",)
    ).fetchone()["user_id"]
    if db.execute("SELECT COUNT(*) AS c FROM topics").fetchone()["c"] == 0:
        topics = [
            ("Онлайн номын сангийн систем", "Вэб хөгжүүлэлт", ganbat, 2),
            ("Эмнэлгийн цаг захиалгын апп", "Мобайл хөгжүүлэлт", ganbat, 1),
            ("Сургалтын мэдээллийн хяналтын самбар", "Өгөгдлийн шинжилгээ", oyun, 2),
            ("Кодын аюулгүй байдлын автомат шинжилгээ", "Кибер аюулгүй байдал", oyun, 1),
        ]
        db.executemany(
            "INSERT INTO topics (title, direction, teacher_id, capacity) "
            "VALUES (?, ?, ?, ?)",
            topics,
        )
