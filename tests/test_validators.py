"""validators.py-ийн unit тест (CI-д автоматаар ажиллана)."""
import pytest

from validators import (ValidationError, parse_id, validate_login,
                        validate_reason)


# ---------- parse_id ----------
@pytest.mark.parametrize("raw, expected", [("1", 1), ("42", 42), ("2147483647", 2**31 - 1)])
def test_parse_id_valid(raw, expected):
    assert parse_id(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "abc", "-1", "0", "1.5", "1;DROP TABLE users",
                                 "2147483648", "٣"])
def test_parse_id_rejects_invalid(raw):
    with pytest.raises(ValidationError):
        parse_id(raw)


# ---------- validate_login ----------
def test_validate_login_normalizes_email():
    assert validate_login("  Temuulen@MUST.edu.mn ", "pw") == ("temuulen@must.edu.mn", "pw")


@pytest.mark.parametrize("email, password", [("", ""), ("a@b.mn", ""), ("", "pw")])
def test_validate_login_rejects_empty(email, password):
    with pytest.raises(ValidationError):
        validate_login(email, password)


@pytest.mark.parametrize("email", ["not-an-email", "a@b", "a b@c.mn", "' OR 1=1 --"])
def test_validate_login_rejects_bad_email(email):
    with pytest.raises(ValidationError):
        validate_login(email, "pw")


def test_validate_login_rejects_too_long_password():
    with pytest.raises(ValidationError):
        validate_login("a@b.mn", "x" * 129)


# ---------- validate_reason ----------
def test_validate_reason_trims_and_accepts():
    assert validate_reason("  Чиглэл тохирохгүй  ") == "Чиглэл тохирохгүй"


@pytest.mark.parametrize("raw", [None, "", "   "])
def test_validate_reason_rejects_empty(raw):
    with pytest.raises(ValidationError):
        validate_reason(raw)


def test_validate_reason_rejects_too_long():
    with pytest.raises(ValidationError):
        validate_reason("а" * 301)
