# ============================================================
#  config.py — Налаштування бота
#  Локально: редагуйте значення нижче
#  На сервері (Railway/VPS): задайте змінні середовища
# ============================================================

import os

# ── 1. ТОКЕН ВАШОГО TELEGRAM-БОТА (від @BotFather) ──────────
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8736802489:AAHr-8FuA26JocaNKbFAYueyEq8OP-ioNts")

# ── 2. TELEGRAM CHAT ID АДМІНІСТРАТОРА ───────────────────────
_admin_raw = os.environ.get("ADMIN_CHAT_ID", "")
ADMIN_CHAT_ID = int(_admin_raw) if _admin_raw.strip() else None

# ── 3. ДАНІ КЛІНІКИ ──────────────────────────────────────────
CLINIC_NAME  = "Медичний центр «Геліос»"
CLINIC_PHONE = "+38 (067) 000-01-50"

# ── 4. ФАЙЛ ДЛЯ ЗБЕРЕЖЕННЯ ЗАЯВОК ───────────────────────────
APPOINTMENTS_FILE = "appointments.csv"

# ── 5. EMAIL-СПОВІЩЕННЯ ───────────────────────────────────────
EMAIL_TO       = os.environ.get("EMAIL_TO",       "helyos.ads@gmail.com")
EMAIL_FROM     = os.environ.get("EMAIL_FROM",     "helyos.ads@gmail.com")
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "rczx gksx aovk psrh")
