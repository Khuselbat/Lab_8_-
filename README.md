# Дипломын сэдэв сонголтын систем

[![Python CI](https://github.com/Khuselbat/Lab_8_-/actions/workflows/ci.yml/badge.svg)](https://github.com/Khuselbat/Lab_8_-/actions/workflows/ci.yml)

**Баг:** Ө.Хүсэлбат (багийн ахлагч), О.Жанцанноров, Э.Энхбат — Программ хангамжийн инженерчлэл, 4-р курс.

**User Story (US-03):** Би төгсөх оюутан учраас сул сэдвийг сонгож хүсэлт илгээхийг хүсэж байна,
ингэснээр багш нарыг биечлэн тойрохгүйгээр, давхцалгүйгээр сэдвээ авна.

Урсгал: `Login → Сэдвийн жагсаалт (US-01) → Сэдэв сонгох (US-03) → Миний сонголт (US-04)`
Багш: `Login → Ирсэн хүсэлт → Зөвшөөрөх / Татгалзах (US-07)`

## Технологи
Python 3, Flask, SQLite, Jinja2 (автомат escape), pytest.

## Ажиллуулах
```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5000
python -m pytest -v      # 49 тест (Lab 5-ын тестүүд + validators unit тест)
```
Хуудас анх ачаалахад `topics.db` үүсч, демо өгөгдөл орно.

| Эрх | Имэйл | Нууц үг |
|---|---|---|
| Оюутан | temuulen@must.edu.mn, naran@must.edu.mn, bold@must.edu.mn | `Student#2026` |
| Багш | ganbat@must.edu.mn, oyun@must.edu.mn | `Teacher#2026` |

(Зөвхөн демо. Бодит ашиглалтад өөрчилнө.) Үйлдвэрлэлийн орчинд `SECRET_KEY=<урт санамсаргүй утга>`
ба HTTPS дор `COOKIE_SECURE=1` орчны хувьсагч тохируулна.

## Кодын бүтэц
| Файл | Үүрэг |
|---|---|
| `app.py` | Route-ууд, нэвтрэлт/эрх, CSRF, security header, алдааны хуудас |
| `services.py` | Бизнесийн логик: сэдэв сонгох, цуцлах, шийдвэрлэх |
| `validators.py` | Input шалгалт |
| `db.py`, `schema.sql` | SQLite холболт, хүснэгтийн бүтэц, демо өгөгдөл |
| `templates/` | HTML загвар |
| `tests/test_app.py` | TC01–TC06 ба нэмэлт тестүүд |

## Security арга хэмжээ
- Нууц үг `scrypt` hash-аар хадгалагдана (plaintext биш)
- Бүх SQL параметртэй (`?`) → SQL Injection-ээс хамгаалалт
- Jinja2 автомат escape + CSP header → XSS-ээс хамгаалалт
- CSRF token бүх POST дээр
- Authentication (session) ба Authorization (оюутан зөвхөн өөрийн хүсэлт; багш зөвхөн өөрийн сэдвийн хүсэлт)
- Input validation (имэйл формат, ID зөвхөн эерэг бүхэл тоо, шалтгааны урт)
- Алдааны мессежэд дотоод мэдээлэл, stack trace харуулахгүй; нэвтрэх алдаа ерөнхий мессежтэй
- Нэг идэвхтэй хүсэлтийн дүрмийг DB-ийн unique index-ээр мөн хамгаалсан

## Тасралтгүй интеграцчилал (CI) — Lab 8
`.github/workflows/ci.yml` нь `push` болон `pull_request` бүрд GitHub Actions дээр автоматаар ажиллана:

1. Кодыг татах (`actions/checkout@v4`)
2. Python 3.12 бэлтгэх (`actions/setup-python@v5`)
3. Хамаарал суулгах (`pip install -r requirements.txt`)
4. Тест ажиллуулах (`python -m pytest -v`)

Тест бүгд амжилттай бол ногоон ✓, нэг нь унавал улаан ✗ болно. Алдаа гарвал GitHub → **Actions** → унасан run → **Run tests** алхмын log-оос шалтгааныг уншиж, засаад дахин push хийнэ.
Ажлын журам, CI-г Definition of Done-той холбосон шалгуурыг [DOD.md](DOD.md)-аас үзнэ.
