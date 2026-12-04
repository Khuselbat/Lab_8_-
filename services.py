"""Бизнесийн логик: сэдэв сонгох (US-03), шийдвэрлэх (US-07).

Бүх SQL нь параметртэй (?) тул SQL Injection-ээс хамгаалагдсан.
Функц бүр өөрийн алдааг BusinessError-оор мэдэгдэнэ.
"""
import sqlite3

from db import get_db


class BusinessError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


LIST_TOPICS_SQL = """
SELECT t.topic_id, t.title, t.direction, t.capacity, u.name AS teacher_name,
       (SELECT COUNT(*) FROM selections s
         WHERE s.topic_id = t.topic_id AND s.status = 'approved') AS taken
  FROM topics t JOIN users u ON u.user_id = t.teacher_id
 ORDER BY t.topic_id
"""


def list_topics():
    """US-01: сэдэв бүрийг 'Сул' / 'Дүүрсэн' төлөвтэй нь буцаана."""
    rows = get_db().execute(LIST_TOPICS_SQL).fetchall()
    return [
        {**dict(r), "status": "Дүүрсэн" if r["taken"] >= r["capacity"] else "Сул"}
        for r in rows
    ]


def get_active_selection(student_id):
    return get_db().execute(
        "SELECT s.selection_id, s.status, s.reject_reason, t.title "
        "FROM selections s JOIN topics t ON t.topic_id = s.topic_id "
        "WHERE s.student_id = ? AND s.status IN ('pending', 'approved')",
        (student_id,),
    ).fetchone()


def get_selection_history(student_id):
    return get_db().execute(
        "SELECT s.selection_id, s.status, s.reject_reason, s.created_at, t.title "
        "FROM selections s JOIN topics t ON t.topic_id = s.topic_id "
        "WHERE s.student_id = ? ORDER BY s.selection_id DESC",
        (student_id,),
    ).fetchall()


def select_topic(student_id, topic_id):
    """US-03 Acceptance Criteria:
    AC1 зөвхөн 'Сул' сэдэвт хүсэлт илгээнэ
    AC2 нэг оюутан зөвхөн нэг идэвхтэй хүсэлттэй
    AC3 амжилттай бол төлөв 'pending'
    """
    db = get_db()
    topic = next((t for t in list_topics() if t["topic_id"] == topic_id), None)
    if topic is None:
        raise BusinessError("Сэдэв олдсонгүй.", 404)
    if topic["status"] != "Сул":
        raise BusinessError("Энэ сэдэв дүүрсэн тул сонгох боломжгүй.", 409)
    if get_active_selection(student_id) is not None:
        raise BusinessError(
            "Танд идэвхтэй хүсэлт байна. Өөр сэдэв сонгохын тулд өмнөх хүсэлтээ цуцална уу.",
            409,
        )
    try:
        db.execute(
            "INSERT INTO selections (student_id, topic_id, status) VALUES (?, ?, 'pending')",
            (student_id, topic_id),
        )
        db.commit()
    except sqlite3.IntegrityError:
        # ux_one_active_per_student: зэрэг илгээсэн хоёр дахь хүсэлт
        db.rollback()
        raise BusinessError("Танд идэвхтэй хүсэлт байна.", 409)
    return topic


def cancel_selection(student_id, selection_id):
    """Оюутан зөвхөн ӨӨРИЙН 'pending' хүсэлтийг цуцална (Authorization)."""
    db = get_db()
    row = db.execute(
        "SELECT student_id, status FROM selections WHERE selection_id = ?",
        (selection_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Хүсэлт олдсонгүй.", 404)
    if row["student_id"] != student_id:
        raise BusinessError("Access denied: хандах эрхгүй.", 403)
    if row["status"] != "pending":
        raise BusinessError("Зөвхөн хүлээгдэж буй хүсэлтийг цуцлах боломжтой.", 409)
    db.execute(
        "UPDATE selections SET status = 'cancelled' WHERE selection_id = ?",
        (selection_id,),
    )
    db.commit()


def list_requests_for_teacher(teacher_id):
    """US-07 AC1: багш зөвхөн өөрийн сэдвүүдэд ирсэн хүсэлтийг харна."""
    return get_db().execute(
        "SELECT s.selection_id, s.status, s.created_at, t.title, u.name AS student_name "
        "FROM selections s "
        "JOIN topics t ON t.topic_id = s.topic_id "
        "JOIN users u ON u.user_id = s.student_id "
        "WHERE t.teacher_id = ? AND s.status IN ('pending', 'approved', 'rejected') "
        "ORDER BY (s.status = 'pending') DESC, s.selection_id DESC",
        (teacher_id,),
    ).fetchall()


def decide_request(teacher_id, selection_id, approve, reason=None):
    """US-07: зөвшөөрөх (сул орон тоо багасна) эсвэл шалтгаантай татгалзах."""
    db = get_db()
    row = db.execute(
        "SELECT s.status, t.teacher_id, t.topic_id FROM selections s "
        "JOIN topics t ON t.topic_id = s.topic_id WHERE s.selection_id = ?",
        (selection_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Хүсэлт олдсонгүй.", 404)
    if row["teacher_id"] != teacher_id:
        raise BusinessError("Access denied: хандах эрхгүй.", 403)
    if row["status"] != "pending":
        raise BusinessError("Энэ хүсэлт аль хэдийн шийдвэрлэгдсэн.", 409)
    if approve:
        topic = next(t for t in list_topics() if t["topic_id"] == row["topic_id"])
        if topic["status"] == "Дүүрсэн":
            raise BusinessError("Сэдвийн орон тоо дүүрсэн тул зөвшөөрөх боломжгүй.", 409)
        db.execute(
            "UPDATE selections SET status = 'approved' WHERE selection_id = ?",
            (selection_id,),
        )
    else:
        db.execute(
            "UPDATE selections SET status = 'rejected', reject_reason = ? "
            "WHERE selection_id = ?",
            (reason, selection_id),
        )
    db.commit()
