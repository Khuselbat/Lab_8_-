"""Дипломын сэдэв сонголтын систем: Flask вэб програм (Lab 5).

Урсгал: Login -> Сэдвийн жагсаалт -> Сэдэв сонгох -> Миний сонголт
        (багш) Login -> Ирсэн хүсэлт -> Зөвшөөрөх / Татгалзах
"""
import os
import secrets
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import db
import services
from services import BusinessError
from validators import ValidationError, parse_id, validate_login, validate_reason

# Хэрэглэгч олдоогүй үед ч хугацаа ижил байлгах (user enumeration-ээс сэргийлнэ)
_DUMMY_HASH = generate_password_hash("dummy-password")


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        # Нууц түлхүүрийг кодонд бичихгүй: орчны хувьсагчаас авна
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get("DATABASE", "topics.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(db.close_db)

    with app.app_context():
        db.init_db(seed=app.config.get("SEED", True))

    # ---------- Аюулгүй байдал: CSRF + header ----------
    @app.before_request
    def csrf_protect():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            if not secrets.compare_digest(sent, session["csrf"]):
                abort(400)

    @app.context_processor
    def inject_globals():
        return {"csrf_token": session.get("csrf", ""), "current_user": g.get("user")}

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
        )
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        return resp

    # ---------- Authentication / Authorization ----------
    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("user_id")
        if uid is not None:
            g.user = db.get_db().execute(
                "SELECT user_id, name, role FROM users WHERE user_id = ?", (uid,)
            ).fetchone()

    def login_required(role):
        def decorator(view):
            @wraps(view)
            def wrapped(*args, **kwargs):
                if g.user is None:
                    return redirect(url_for("login"))
                if g.user["role"] != role:
                    abort(403)  # Authorization: буруу эрхтэй хэрэглэгч
                return view(*args, **kwargs)
            return wrapped
        return decorator

    # ---------- Алдааны хуудас (нууц мэдээлэл харуулахгүй) ----------
    def error_page(code, text):
        return render_template("error.html", code=code, text=text), code

    @app.errorhandler(400)
    def e400(_e):
        return error_page(400, "Хүсэлт буруу байна.")

    @app.errorhandler(403)
    def e403(_e):
        return error_page(403, "Access denied: хандах эрхгүй.")

    @app.errorhandler(404)
    def e404(_e):
        return error_page(404, "Хуудас олдсонгүй.")

    @app.errorhandler(413)
    def e413(_e):
        return error_page(413, "Хүсэлт хэт том байна.")

    @app.errorhandler(500)
    def e500(_e):
        return error_page(500, "Системийн алдаа гарлаа. Дараа дахин оролдоно уу.")

    @app.errorhandler(BusinessError)
    def business_error(e):
        if e.status in (403, 404):
            return error_page(e.status, e.message)
        flash(e.message, "error")
        return redirect(url_for("index"))

    # ---------- Routes ----------
    @app.get("/")
    def index():
        if g.user is None:
            return redirect(url_for("login"))
        return redirect(url_for("topics" if g.user["role"] == "student" else "requests_page"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            try:
                email, password = validate_login(
                    request.form.get("email"), request.form.get("password")
                )
            except ValidationError as e:
                flash(str(e), "error")
                return render_template("login.html"), 400
            user = db.get_db().execute(
                "SELECT user_id, password_hash FROM users WHERE email = ?", (email,)
            ).fetchone()
            ok = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, password)
            if not (user and ok):
                # Ямар талбар буруу болохыг хэлэхгүй
                flash("Имэйл эсвэл нууц үг буруу байна.", "error")
                return render_template("login.html"), 401
            session.clear()
            session["user_id"] = user["user_id"]
            session["csrf"] = secrets.token_hex(16)
            return redirect(url_for("index"))
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    # --- Оюутан ---
    @app.get("/topics")
    @login_required("student")
    def topics():
        return render_template(
            "topics.html",
            topics=services.list_topics(),
            active=services.get_active_selection(g.user["user_id"]),
        )

    @app.post("/topics/<topic_id>/select")
    @login_required("student")
    def select_topic(topic_id):
        try:
            tid = parse_id(topic_id)
        except ValidationError:
            abort(400)
        topic = services.select_topic(g.user["user_id"], tid)
        flash(f"Хүсэлт илгээгдлээ: «{topic['title']}». Төлөв: Хүлээгдэж буй.", "ok")
        return redirect(url_for("my_selection"))

    @app.get("/my-selection")
    @login_required("student")
    def my_selection():
        return render_template(
            "my_selection.html", history=services.get_selection_history(g.user["user_id"])
        )

    @app.post("/selections/<selection_id>/cancel")
    @login_required("student")
    def cancel(selection_id):
        try:
            sid = parse_id(selection_id)
        except ValidationError:
            abort(400)
        services.cancel_selection(g.user["user_id"], sid)
        flash("Хүсэлт цуцлагдлаа.", "ok")
        return redirect(url_for("my_selection"))

    # --- Багш ---
    @app.get("/teacher/requests")
    @login_required("teacher")
    def requests_page():
        return render_template(
            "requests.html", rows=services.list_requests_for_teacher(g.user["user_id"])
        )

    @app.post("/teacher/requests/<selection_id>/decide")
    @login_required("teacher")
    def decide(selection_id):
        try:
            sid = parse_id(selection_id)
        except ValidationError:
            abort(400)
        action = request.form.get("action")
        if action == "approve":
            services.decide_request(g.user["user_id"], sid, approve=True)
            flash("Хүсэлт зөвшөөрөгдлөө.", "ok")
        elif action == "reject":
            try:
                reason = validate_reason(request.form.get("reason"))
            except ValidationError as e:
                flash(str(e), "error")
                return redirect(url_for("requests_page"))
            services.decide_request(g.user["user_id"], sid, approve=False, reason=reason)
            flash("Хүсэлт татгалзагдлаа.", "ok")
        else:
            abort(400)
        return redirect(url_for("requests_page"))

    return app


if __name__ == "__main__":
    # debug=False: debugger-ээр дотоод мэдээлэл ил гаргахгүй
    create_app().run(debug=False)
