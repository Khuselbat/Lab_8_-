"""Lab 5 test case-үүд (TC01-TC06) + аюулгүй байдал, Acceptance Criteria шалгалт."""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import create_app  # noqa: E402

STUDENT1 = ("temuulen@must.edu.mn", "Student#2026")
STUDENT2 = ("naran@must.edu.mn", "Student#2026")
TEACHER1 = ("ganbat@must.edu.mn", "Teacher#2026")   # topic 1 (cap 2), topic 2 (cap 1)
TEACHER2 = ("oyun@must.edu.mn", "Teacher#2026")     # topic 3, topic 4


@pytest.fixture()
def app(tmp_path):
    return create_app({"TESTING": True, "DATABASE": str(tmp_path / "t.db")})


@pytest.fixture()
def client(app):
    return app.test_client()


def token(c):
    c.get("/login")
    with c.session_transaction() as s:
        return s["csrf"]


def login(c, creds):
    return c.post("/login", data={"email": creds[0], "password": creds[1],
                                  "csrf_token": token(c)})


def post(c, url, follow_redirects=False, **data):
    with c.session_transaction() as s:
        data["csrf_token"] = s["csrf"]
    return c.post(url, data=data, follow_redirects=follow_redirects)


def html(r):
    return r.get_data(as_text=True)


# ---------------- TC01-TC06 ----------------
def test_tc01_login_success(client):
    r = login(client, STUDENT1)
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    assert "Сэдвийн жагсаалт" in html(client.get("/topics"))


def test_tc02_select_free_topic_creates_pending_request(client):
    login(client, STUDENT1)
    r = post(client, "/topics/1/select", follow_redirects=True)
    assert "Хүсэлт илгээгдлээ" in html(r)          # AC3
    assert "Хүлээгдэж буй" in html(r)


def test_tc03_no_selection_shows_message(client):
    login(client, STUDENT1)
    assert "Сонголт байхгүй" in html(client.get("/my-selection"))


def test_tc04_access_denied_for_other_users_data(client):
    # Student 1 хүсэлт үүсгэнэ, Student 2 түүнийг цуцлах гэж оролдоно
    login(client, STUDENT1)
    post(client, "/topics/1/select")
    c2 = client.application.test_client()
    login(c2, STUDENT2)
    r = post(c2, "/selections/1/cancel")
    assert r.status_code == 403 and "Access denied" in html(r)
    # Оюутан багшийн хуудсанд орж болохгүй
    assert c2.get("/teacher/requests").status_code == 403
    # Хүсэлт өөрчлөгдөөгүй
    assert "Хүлээгдэж буй" in html(client.get("/my-selection"))


def test_tc05_empty_input_validation_error(client):
    r = client.post("/login", data={"email": "", "password": "", "csrf_token": token(client)})
    assert r.status_code == 400 and "оруулна уу" in html(r)


@pytest.mark.parametrize("bad_id", ["abc", "-1", "0", "1;DROP TABLE users", "99999999999999"])
def test_tc06_invalid_input_rejected(client, bad_id):
    login(client, STUDENT1)
    assert post(client, f"/topics/{bad_id}/select").status_code in (400, 404)


# ---------------- Acceptance Criteria (US-03) ----------------
def test_ac1_cannot_select_full_topic(client, app):
    # topic 2 багтаамж 1: Student 1 сонгож, багш зөвшөөрнө -> дүүрнэ
    login(client, STUDENT1)
    post(client, "/topics/2/select")
    t = app.test_client()
    login(t, TEACHER1)
    post(t, "/teacher/requests/1/decide", action="approve")
    c2 = app.test_client()
    login(c2, STUDENT2)
    assert "Дүүрсэн" in html(c2.get("/topics"))
    r = post(c2, "/topics/2/select", follow_redirects=True)
    assert "дүүрсэн" in html(r)
    assert "Сонголт байхгүй" in html(c2.get("/my-selection"))


def test_ac2_one_active_request_per_student(client):
    login(client, STUDENT1)
    post(client, "/topics/1/select")
    r = post(client, "/topics/3/select", follow_redirects=True)
    assert "идэвхтэй хүсэлт" in html(r)
    # Цуцалсны дараа өөр сэдэв сонгож болно
    post(client, "/selections/1/cancel")
    assert "Хүсэлт илгээгдлээ" in html(post(client, "/topics/3/select", follow_redirects=True))


def test_db_enforces_one_active_request(app):
    with app.app_context():
        con = sqlite3.connect(app.config["DATABASE"])
        con.execute("INSERT INTO selections (student_id, topic_id) VALUES (1, 1)")
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("INSERT INTO selections (student_id, topic_id) VALUES (1, 2)")


# ---------------- US-07 багшийн шийдвэр ----------------
def test_teacher_sees_only_own_requests_and_cannot_decide_others(client, app):
    login(client, STUDENT1)
    post(client, "/topics/1/select")                       # Ganbat-ийн сэдэв
    t2 = app.test_client()
    login(t2, TEACHER2)                                    # Oyun
    assert "Одоогоор хүсэлт ирээгүй" in html(t2.get("/teacher/requests"))
    assert post(t2, "/teacher/requests/1/decide", action="approve").status_code == 403


def test_reject_requires_reason_and_approve_updates_capacity(client, app):
    login(client, STUDENT1)
    post(client, "/topics/1/select")
    t = app.test_client()
    login(t, TEACHER1)
    r = post(t, "/teacher/requests/1/decide", action="reject", reason="  ", follow_redirects=True)
    assert "шалтгаанаа бичнэ" in html(r)
    post(t, "/teacher/requests/1/decide", action="approve")
    assert "(1/2)" in html(client.get("/topics"))
    assert "Баталгаажсан" in html(client.get("/my-selection"))


# ---------------- Security ----------------
def test_login_required(client):
    assert client.get("/topics").status_code == 302
    assert client.get("/my-selection").status_code == 302


def test_csrf_rejected_without_token(client):
    login(client, STUDENT1)
    assert client.post("/topics/1/select", data={}).status_code == 400


def test_wrong_credentials_generic_message(client):
    r = login(client, ("temuulen@must.edu.mn", "wrong-pass"))
    r2 = login(client, ("nobody@must.edu.mn", "wrong-pass"))
    assert r.status_code == r2.status_code == 401
    assert "Имэйл эсвэл нууц үг буруу" in html(r)
    assert "Имэйл эсвэл нууц үг буруу" in html(r2)


def test_sql_injection_in_login_does_not_bypass(client):
    r = client.post("/login", data={"email": "' OR 1=1 --@x.mn", "password": "' OR '1'='1",
                                    "csrf_token": token(client)})
    assert r.status_code in (400, 401)
    assert client.get("/topics").status_code == 302       # нэвтрээгүй хэвээр


def test_passwords_are_hashed_not_plaintext(app):
    con = sqlite3.connect(app.config["DATABASE"])
    for (h,) in con.execute("SELECT password_hash FROM users"):
        assert "Student#2026" not in h and "Teacher#2026" not in h
        assert h.startswith(("scrypt:", "pbkdf2:"))


def test_xss_output_is_escaped(client, app):
    con = sqlite3.connect(app.config["DATABASE"])
    con.execute("INSERT INTO topics (title, direction, teacher_id, capacity) "
                "VALUES ('<script>alert(1)</script>', 'x', 4, 1)")
    con.commit()
    login(client, STUDENT1)
    body = html(client.get("/topics"))
    assert "<script>alert(1)</script>" not in body and "&lt;script&gt;" in body


def test_security_headers_and_cookie_flags(client):
    r = client.get("/login")
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "HttpOnly" in r.headers["Set-Cookie"]


def test_error_pages_do_not_leak_internals(client):
    r = client.get("/no/such/page")
    assert r.status_code == 404
    assert "Traceback" not in html(r) and "sqlite" not in html(r).lower()
