-- Дипломын сэдэв сонголтын систем: өгөгдлийн сангийн бүтэц
-- Хамаарал: 1 багш -> N сэдэв, 1 сэдэв -> N хүсэлт, 1 оюутан -> N хүсэлт (түүхтэй)

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,              -- plaintext хадгалахгүй
    role          TEXT    NOT NULL CHECK (role IN ('student', 'teacher'))
);

CREATE TABLE IF NOT EXISTS topics (
    topic_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    direction  TEXT    NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES users(user_id),
    capacity   INTEGER NOT NULL CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS selections (
    selection_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id    INTEGER NOT NULL REFERENCES users(user_id),
    topic_id      INTEGER NOT NULL REFERENCES topics(topic_id),
    status        TEXT    NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
    reject_reason TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- AC2: нэг оюутан нэг дор зөвхөн нэг идэвхтэй хүсэлттэй.
-- Өгөгдлийн сангийн түвшинд хамгаална (хоёр зэрэг хүсэлт илгээсэн ч давхардахгүй).
CREATE UNIQUE INDEX IF NOT EXISTS ux_one_active_per_student
    ON selections(student_id) WHERE status IN ('pending', 'approved');
