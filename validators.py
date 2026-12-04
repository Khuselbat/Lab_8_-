"""Хэрэглэгчийн input шалгах функцүүд (хоосон / буруу утгыг хүлээж авахгүй)."""
import re

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$")
MAX_PASSWORD_LEN = 128
MAX_REASON_LEN = 300


class ValidationError(ValueError):
    """Хэрэглэгчид харуулахад аюулгүй мессежтэй алдаа."""


def validate_login(email, password):
    email = (email or "").strip().lower()
    password = password or ""
    if not email or not password:
        raise ValidationError("Имэйл болон нууц үгээ оруулна уу.")
    if len(email) > 320 or not EMAIL_RE.match(email):
        raise ValidationError("Имэйл хаяг буруу форматтай байна.")
    if len(password) > MAX_PASSWORD_LEN:
        raise ValidationError("Нууц үг хэт урт байна.")
    return email, password


def parse_id(raw):
    """URL/форм дахь ID зөвхөн эерэг бүхэл тоо байх ёстой."""
    if raw is None or not str(raw).isascii() or not str(raw).isdigit():
        raise ValidationError("Буруу ID.")
    value = int(raw)
    if value <= 0 or value > 2**31 - 1:
        raise ValidationError("Буруу ID.")
    return value


def validate_reason(raw):
    reason = (raw or "").strip()
    if not reason:
        raise ValidationError("Татгалзах шалтгаанаа бичнэ үү.")
    if len(reason) > MAX_REASON_LEN:
        raise ValidationError(f"Шалтгаан {MAX_REASON_LEN} тэмдэгтээс хэтрэхгүй байна.")
    return reason
