#!/usr/bin/env python3
# ============================================================
#  bot.py — Telegram-бот Медичного центру «Геліос», Дніпро
#  Запуск:  python bot.py
# ============================================================

import logging
import smtplib
from email.mime.text import MIMEText
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

import config
from medical_data import (
    DOCTORS, SERVICES, FAQS, HOURS, LOCATION, DEPARTMENTS,
    BRANCHES, BRANCHES_DNIPRO, BRANCHES_SAMAR,
)
from appointments_manager import save_appointment

# ── Логування ────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ── Стани розмови ─────────────────────────────────────────────
(
    MAIN_MENU,
    SEARCH_QUERY,
    BOOK_NAME,
    BOOK_PHONE,
    BOOK_DEPT,
    BOOK_DOCTOR,
    BOOK_DATE,
    BOOK_REASON,
    BOOK_CONFIRM,
) = range(9)


# ════════════════════════════════════════════════════════════
#  КЛАВІАТУРИ
# ════════════════════════════════════════════════════════════

def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Записатися на прийом",      callback_data="book")],
        [InlineKeyboardButton("🔍 Пошук інформації",          callback_data="search")],
        [InlineKeyboardButton("👨‍⚕️ Наші лікарі",              callback_data="doctors")],
        [InlineKeyboardButton("🏥 Послуги та лікування",      callback_data="services")],
        [InlineKeyboardButton("🕐 Графік роботи та адреса",   callback_data="hours")],
        [InlineKeyboardButton("❓ Часті запитання",            callback_data="faqs")],
    ])


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏠 Повернутися до меню", callback_data="main_menu")]
    ])


# ════════════════════════════════════════════════════════════
#  /start  ТА  /help
# ════════════════════════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    user = update.effective_user
    text = (
        f"👋 Вітаємо, *{user.first_name}*!\n\n"
        f"Ласкаво просимо до *{config.CLINIC_NAME}* 🏥\n\n"
        "Я ваш віртуальний асистент. Ось чим я можу допомогти:\n\n"
        "📅 *Запис на прийом* — залиште заявку, і наш адміністратор передзвонить для підтвердження\n"
        "🔍 *Пошук* — знайдіть лікаря, послугу або відповідь на запитання\n"
        "👨‍⚕️ *Наші лікарі* — перегляд за відділеннями\n"
        "🏥 *Послуги* — повний перелік лікування та діагностики\n"
        "🕐 *Графік та адреса* — години роботи та наші філії\n"
        "❓ *Часті запитання* — швидкі відповіді для пацієнтів\n\n"
        "Як я можу вам допомогти сьогодні?"
    )
    if update.message:
        await update.message.reply_text(
            text, reply_markup=main_menu_keyboard(), parse_mode="Markdown"
        )
    else:
        await update.callback_query.edit_message_text(
            text, reply_markup=main_menu_keyboard(), parse_mode="Markdown"
        )
    return MAIN_MENU


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 *Доступні команди*\n\n"
        "/start    — Головне меню\n"
        "/book     — Записатися на прийом\n"
        "/doctors  — Наші лікарі\n"
        "/services — Послуги та лікування\n"
        "/hours    — Графік роботи та адреси\n"
        "/faqs     — Часті запитання\n"
        "/cancel   — Скасувати поточну дію\n\n"
        "Також можна використовувати кнопки меню для навігації.",
        parse_mode="Markdown",
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "✅ Дію скасовано. Повертаємось до головного меню.",
        reply_markup=main_menu_keyboard(),
    )
    return MAIN_MENU


# ════════════════════════════════════════════════════════════
#  МАРШРУТИЗАТОР ГОЛОВНОГО МЕНЮ
# ════════════════════════════════════════════════════════════

async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    data = query.data

    # ── Повернення до меню ───────────────────────────────────
    if data == "main_menu":
        await query.edit_message_text(
            f"🏠 *{config.CLINIC_NAME}* — Головне меню",
            reply_markup=main_menu_keyboard(),
            parse_mode="Markdown",
        )
        return MAIN_MENU

    # ── Пошук ────────────────────────────────────────────────
    if data == "search":
        await query.edit_message_text(
            "🔍 *Пошук*\n\n"
            "Введіть ключове слово для пошуку в базі клініки.\n"
            "_(наприклад: «хірург», «реабілітація», «УЗД», «аналізи»)_",
            parse_mode="Markdown",
        )
        return SEARCH_QUERY

    # ── Запис на прийом ──────────────────────────────────────
    if data == "book":
        await query.edit_message_text(
            "📅 *Запис на прийом*\n\n"
            "Я збережу ваші дані, і наш адміністратор передзвонить вам протягом кількох годин для підтвердження.\n\n"
            "➤ Крок 1 з 6 — Введіть ваше *прізвище, ім'я та по батькові*:",
            parse_mode="Markdown",
        )
        return BOOK_NAME

    # ── Лікарі ──────────────────────────────────────────────
    if data == "doctors":
        await _show_departments(query)
        return MAIN_MENU

    # ── Відділення → список лікарів ─────────────────────────
    if data.startswith("dept_"):
        dept = data[5:]
        await _show_doctors_in_dept(query, dept)
        return MAIN_MENU

    # ── Послуги ──────────────────────────────────────────────
    if data == "services":
        await _show_services(query)
        return MAIN_MENU

    # ── Графік та адреса ─────────────────────────────────────
    if data == "hours":
        await _show_hours(query)
        return MAIN_MENU

    if data == "branches_dnipro":
        await _show_branches(query, BRANCHES_DNIPRO, "Дніпрі")
        return MAIN_MENU

    if data == "branches_samar":
        await _show_branches(query, BRANCHES_SAMAR, "Самарі")
        return MAIN_MENU

    # ── Часті запитання ──────────────────────────────────────
    if data == "faqs":
        await _show_faqs(query)
        return MAIN_MENU

    return MAIN_MENU


# ════════════════════════════════════════════════════════════
#  ІНФОРМАЦІЙНІ РОЗДІЛИ
# ════════════════════════════════════════════════════════════

async def _show_departments(query) -> None:
    buttons = [
        [InlineKeyboardButton(f"🩺 {dept}", callback_data=f"dept_{dept}")]
        for dept in DEPARTMENTS
    ]
    buttons.append([InlineKeyboardButton("🏠 Головне меню", callback_data="main_menu")])
    await query.edit_message_text(
        "👨‍⚕️ *Наші відділення*\n\nОберіть відділення для перегляду лікарів:",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def _show_doctors_in_dept(query, dept: str) -> None:
    doctors = [d for d in DOCTORS if d["department"] == dept]
    if not doctors:
        text = f"😕 У відділенні *{dept}* лікарів ще не додано."
    else:
        text = f"👨‍⚕️ *{dept}*\n\n"
        for doc in doctors:
            text += f"• *{doc['name']}*\n"
            text += f"  🎓 {doc['specialty']}\n"
            text += f"  📅 {doc['availability']}\n"
            if doc.get("languages"):
                text += f"  🗣 {', '.join(doc['languages'])}\n"
            text += "\n"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Назад до відділень", callback_data="doctors")],
        [InlineKeyboardButton("🏠 Головне меню",       callback_data="main_menu")],
    ])
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")


async def _show_services(query) -> None:
    text = "🏥 *Послуги та лікування*\n\n"
    for category, items in SERVICES.items():
        text += f"*{category}*\n"
        for item in items:
            text += f"  • {item}\n"
        text += "\n"
    if len(text) > 4000:
        text = text[:3997] + "…"
    await query.edit_message_text(
        text, reply_markup=back_to_menu_keyboard(), parse_mode="Markdown"
    )


async def _show_hours(query) -> None:
    text = (
        f"🕐 *Графік роботи*\n\n"
        f"{HOURS}\n\n"
        f"📞 *Телефон:* {LOCATION['phone']}\n"
        f"_(натисніть на номер, щоб зателефонувати)_\n\n"
        f"📧 *Email:* {LOCATION['email']}\n"
        f"🌐 *Сайт:* helyos.com.ua\n"
        f"📘 *Facebook:* [HelyosDnipro]({LOCATION['facebook']})\n"
        f"📸 *Instagram:* [helyos.medical]({LOCATION['instagram_main']})"
        f"  |  [helyos.medical.samar]({LOCATION['instagram_samar']})"
    )
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📍 Філії в Дніпрі", callback_data="branches_dnipro"),
            InlineKeyboardButton("📍 Філії в Самарі", callback_data="branches_samar"),
        ],
        [InlineKeyboardButton("🏠 Повернутися до меню", callback_data="main_menu")],
    ])
    await query.edit_message_text(
        text, reply_markup=keyboard, parse_mode="Markdown",
        disable_web_page_preview=True,
    )


async def _show_branches(query, branches: list, city: str) -> None:
    text = f"📍 *Філії в {city}*\n\n"
    for b in branches:
        text += f"📌 *{b['name']}*\n{b['hours']}\n\n"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Назад до графіку", callback_data="hours")],
        [InlineKeyboardButton("🏠 Головне меню",      callback_data="main_menu")],
    ])
    await query.edit_message_text(
        text.strip(), reply_markup=keyboard, parse_mode="Markdown",
    )


async def _show_faqs(query) -> None:
    text = "❓ *Часті запитання*\n\n"
    for i, faq in enumerate(FAQS, 1):
        entry = f"*{i}. {faq['q']}*\n{faq['a']}\n\n"
        if len(text) + len(entry) > 4000:
            text += "_…більше запитань — на сайті helyos.com.ua_"
            break
        text += entry
    await query.edit_message_text(
        text, reply_markup=back_to_menu_keyboard(), parse_mode="Markdown"
    )


# ════════════════════════════════════════════════════════════
#  ПОШУК
# ════════════════════════════════════════════════════════════

async def handle_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    raw = update.message.text.strip()
    kw = raw.lower()
    results = []

    # Пошук лікарів
    for doc in DOCTORS:
        if (kw in doc["name"].lower()
                or kw in doc["department"].lower()
                or kw in doc["specialty"].lower()):
            results.append(
                f"👨‍⚕️ *{doc['name']}* — {doc['department']}\n"
                f"   _{doc['specialty']}_"
            )

    # Пошук послуг
    for category, items in SERVICES.items():
        if kw in category.lower():
            for item in items:
                results.append(f"🏥 *{item}* _(розділ: {category})_")
        else:
            for item in items:
                if kw in item.lower():
                    results.append(f"🏥 *{item}* _(розділ: {category})_")

    # Пошук у FAQ
    for faq in FAQS:
        if kw in faq["q"].lower() or kw in faq["a"].lower():
            results.append(f"❓ *{faq['q']}*\n   _{faq['a']}_")

    # Пошук за ключовими словами контактів
    contact_kw = ["графік", "адрес", "телефон", "email", "сайт", "часи", "робот",
                  "відчин", "парковк", "проїзд", "філі", "контакт", "ламан",
                  "вернадськ", "зоряний", "самар", "сімферопол"]
    if any(k in kw for k in contact_kw):
        results.append(
            f"🕐 *Графік та адреси*\n"
            f"   _{LOCATION['phone']} | {LOCATION['email']}_\n"
            "   _(натисніть «Графік роботи та адреса» в меню для деталей)_"
        )

    if results:
        header = f"🔍 Результати за *\"{raw}\"* — знайдено: {len(results)}\n\n"
        body = "\n\n".join(results[:8])
        if len(results) > 8:
            body += f"\n\n_… та ще {len(results) - 8}. Спробуйте точніший запит._"
        text = header + body
    else:
        text = (
            f"😕 За запитом *\"{raw}\"* нічого не знайдено.\n\n"
            "Спробуйте інші ключові слова, наприклад:\n"
            "• Прізвище лікаря\n"
            "• Назву відділення _(хірургія, кардіологія)_\n"
            "• Послугу _(УЗД, аналізи, Check-up)_\n"
            "• Тему _(запис, страховка, парковка)_"
        )

    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔍 Шукати ще", callback_data="search")],
            [InlineKeyboardButton("🏠 Головне меню", callback_data="main_menu")],
        ]),
        parse_mode="Markdown",
    )
    return MAIN_MENU


# ════════════════════════════════════════════════════════════
#  ЗАПИС НА ПРИЙОМ — ПОКРОКОВИЙ ДІАЛОГ
# ════════════════════════════════════════════════════════════

# Крок 1: ПІБ
async def book_get_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name = update.message.text.strip()
    if len(name) < 2:
        await update.message.reply_text(
            "⚠️ Введіть, будь ласка, повне ПІБ (не менше 2 символів)."
        )
        return BOOK_NAME

    context.user_data["name"] = name
    await update.message.reply_text(
        f"✅ Дякуємо, *{name}*!\n\n"
        "➤ Крок 2 з 6 — Введіть ваш *номер телефону*, "
        "щоб адміністратор міг вам передзвонити:\n"
        "_(наприклад: +38 067 000 01 50)_",
        parse_mode="Markdown",
    )
    return BOOK_PHONE


# Крок 2: Телефон
async def book_get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    phone = update.message.text.strip()
    if not phone:
        await update.message.reply_text(
            "⚠️ Будь ласка, введіть номер телефону."
        )
        return BOOK_PHONE

    context.user_data["phone"] = phone

    buttons = [
        [InlineKeyboardButton(dept, callback_data=f"bookdept_{i}")]
        for i, dept in enumerate(DEPARTMENTS)
    ]
    await update.message.reply_text(
        "➤ Крок 3 з 6 — Оберіть *відділення*, до якого хочете записатися:",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )
    return BOOK_DEPT


# Крок 3: Відділення (callback)
async def book_get_dept(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    dept = DEPARTMENTS[int(query.data[9:])]   # індекс → назва відділення
    context.user_data["department"] = dept

    dept_doctors = [d for d in DOCTORS if d["department"] == dept]
    context.user_data["dept_doctors"] = dept_doctors
    buttons = [
        [InlineKeyboardButton(d["name"], callback_data=f"bookdoc_{i}")]
        for i, d in enumerate(dept_doctors)
    ]
    buttons.append(
        [InlineKeyboardButton("Без переваг / Перший доступний", callback_data="bookdoc_any")]
    )

    await query.edit_message_text(
        f"✅ Відділення *{dept}* обрано.\n\n"
        "➤ Крок 4 з 6 — Бажаєте записатися до *конкретного лікаря*?",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )
    return BOOK_DOCTOR


# Крок 4: Лікар (callback)
async def book_get_doctor(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    raw = query.data[8:]    # прибираємо "bookdoc_"
    if raw == "any":
        context.user_data["doctor"] = "Без переваг"
    else:
        dept_doctors = context.user_data.get("dept_doctors", [])
        context.user_data["doctor"] = dept_doctors[int(raw)]["name"]

    await query.edit_message_text(
        "➤ Крок 5 з 6 — Яка *бажана дата* прийому?\n\n"
        "Введіть у форматі: *ДД.ММ.РРРР*\n"
        "_(наприклад: 28.03.2026)_\n\n"
        "Якщо дата гнучка — напишіть *«якнайшвидше»* або *«будь-який зручний день»*.",
        parse_mode="Markdown",
    )
    return BOOK_DATE


# Крок 5: Дата (текст)
async def book_get_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["preferred_date"] = update.message.text.strip()

    await update.message.reply_text(
        "➤ Крок 6 з 6 — Коротко опишіть *причину звернення* або основні симптоми:\n\n"
        "_(наприклад: щорічний огляд, біль у коліні, болить горло, після операції…)_",
        parse_mode="Markdown",
    )
    return BOOK_REASON


# Крок 6: Причина → підтвердження
async def book_get_reason(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["reason"] = update.message.text.strip()
    d = context.user_data

    summary = (
        "📋 *Перевірте ваш запит на запис:*\n\n"
        f"👤 *ПІБ:*            {d['name']}\n"
        f"📞 *Телефон:*        {d['phone']}\n"
        f"🏥 *Відділення:*     {d['department']}\n"
        f"👨‍⚕️ *Лікар:*          {d['doctor']}\n"
        f"📅 *Бажана дата:*    {d['preferred_date']}\n"
        f"📝 *Причина:*        {d['reason']}\n\n"
        "Наш адміністратор передзвонить вам для підтвердження часу.\n\n"
        "Все вірно?"
    )
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Підтвердити і надіслати", callback_data="confirm_yes"),
            InlineKeyboardButton("❌ Скасувати",               callback_data="confirm_no"),
        ]
    ])
    await update.message.reply_text(summary, reply_markup=keyboard, parse_mode="Markdown")
    return BOOK_CONFIRM


# Підтвердження запису
async def book_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    if query.data == "confirm_yes":
        appt_data = context.user_data.copy()
        appt_data["telegram_user"] = (
            f"@{query.from_user.username}" if query.from_user.username
            else str(query.from_user.id)
        )
        appt_id = save_appointment(appt_data)

        # Email-сповіщення
        if config.EMAIL_TO and config.EMAIL_FROM and config.EMAIL_PASSWORD:
            try:
                body = (
                    f"Новий запит на запис — №{appt_id}\n\n"
                    f"ПІБ: {appt_data['name']}\n"
                    f"Телефон: {appt_data['phone']}\n"
                    f"Відділення: {appt_data['department']}\n"
                    f"Лікар: {appt_data['doctor']}\n"
                    f"Бажана дата: {appt_data['preferred_date']}\n"
                    f"Причина: {appt_data['reason']}\n"
                    f"Telegram: {appt_data['telegram_user']}"
                )
                msg = MIMEText(body, "plain", "utf-8")
                msg["Subject"] = f"Новий запис №{appt_id} — {appt_data['name']}"
                msg["From"] = config.EMAIL_FROM
                msg["To"] = config.EMAIL_TO
                with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                    smtp.login(config.EMAIL_FROM, config.EMAIL_PASSWORD)
                    smtp.send_message(msg)
                logger.info(f"Email-сповіщення надіслано на {config.EMAIL_TO}")
            except Exception as exc:
                logger.error(f"Не вдалося надіслати email: {exc}")

        # Повідомлення адміністратору
        if config.ADMIN_CHAT_ID:
            admin_msg = (
                f"🔔 *Новий запит на запис — №{appt_id}*\n\n"
                f"👤 {appt_data['name']}\n"
                f"📞 {appt_data['phone']}\n"
                f"🏥 {appt_data['department']} — {appt_data['doctor']}\n"
                f"📅 Бажана дата: {appt_data['preferred_date']}\n"
                f"📝 Причина: {appt_data['reason']}\n"
                f"💬 Telegram: {appt_data['telegram_user']}"
            )
            try:
                await context.bot.send_message(
                    chat_id=config.ADMIN_CHAT_ID,
                    text=admin_msg,
                    parse_mode="Markdown",
                )
            except Exception as exc:
                logger.error(f"Не вдалося надіслати повідомлення адміністратору: {exc}")

        await query.edit_message_text(
            f"✅ *Запит на запис надіслано!*\n\n"
            f"🆔 Номер заявки: *№{appt_id}*\n\n"
            f"Наш адміністратор передзвонить вам на номер *{appt_data['phone']}* "
            f"найближчим часом для підтвердження зручного часу прийому.\n\n"
            f"З термінових питань телефонуйте:\n"
            f"📞 *{config.CLINIC_PHONE}*",
            reply_markup=back_to_menu_keyboard(),
            parse_mode="Markdown",
        )
        context.user_data.clear()

    else:
        await query.edit_message_text(
            "❌ *Запит скасовано.*\n\nЗаявку не збережено. "
            "Ви можете записатися в будь-який зручний час!",
            reply_markup=main_menu_keyboard(),
            parse_mode="Markdown",
        )
        context.user_data.clear()

    return MAIN_MENU


# ════════════════════════════════════════════════════════════
#  КОМАНДНІ СКОРОЧЕННЯ
# ════════════════════════════════════════════════════════════

async def cmd_book(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "📅 *Запис на прийом*\n\n"
        "➤ Крок 1 з 6 — Введіть ваше *прізвище, ім'я та по батькові*:",
        parse_mode="Markdown",
    )
    return BOOK_NAME


async def cmd_doctors(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [
        [InlineKeyboardButton(f"🩺 {dept}", callback_data=f"dept_{dept}")]
        for dept in DEPARTMENTS
    ]
    buttons.append([InlineKeyboardButton("🏠 Головне меню", callback_data="main_menu")])
    await update.message.reply_text(
        "👨‍⚕️ *Наші відділення* — оберіть для перегляду лікарів:",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown",
    )


async def cmd_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "🏥 *Послуги та лікування*\n\n"
    for category, items in SERVICES.items():
        text += f"*{category}*\n"
        for item in items:
            text += f"  • {item}\n"
        text += "\n"
    if len(text) > 4000:
        text = text[:3997] + "…"
    await update.message.reply_text(
        text, reply_markup=back_to_menu_keyboard(), parse_mode="Markdown"
    )


async def cmd_hours(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        f"🕐 *Графік роботи*\n\n"
        f"{HOURS}\n\n"
        f"📞 *Телефон:* {LOCATION['phone']}\n"
        f"_(натисніть на номер, щоб зателефонувати)_\n\n"
        f"📧 *Email:* {LOCATION['email']}\n"
        f"🌐 *Сайт:* helyos.com.ua\n"
        f"📘 *Facebook:* [HelyosDnipro]({LOCATION['facebook']})\n"
        f"📸 *Instagram:* [helyos.medical]({LOCATION['instagram_main']})"
        f"  |  [helyos.medical.samar]({LOCATION['instagram_samar']})"
    )
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📍 Філії в Дніпрі", callback_data="branches_dnipro"),
            InlineKeyboardButton("📍 Філії в Самарі", callback_data="branches_samar"),
        ],
        [InlineKeyboardButton("🏠 Повернутися до меню", callback_data="main_menu")],
    ])
    await update.message.reply_text(
        text, reply_markup=keyboard, parse_mode="Markdown",
        disable_web_page_preview=True,
    )


async def cmd_faqs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "❓ *Часті запитання*\n\n"
    for i, faq in enumerate(FAQS, 1):
        entry = f"*{i}. {faq['q']}*\n{faq['a']}\n\n"
        if len(text) + len(entry) > 4000:
            break
        text += entry
    await update.message.reply_text(
        text, reply_markup=back_to_menu_keyboard(), parse_mode="Markdown"
    )


# ── Повідомлення не розпізнано ────────────────────────────────
async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Не розумію вашого запиту. Скористайтеся /start для виклику меню.",
        reply_markup=main_menu_keyboard(),
    )


# ════════════════════════════════════════════════════════════
#  НАЛАШТУВАННЯ ЗАСТОСУНКУ
# ════════════════════════════════════════════════════════════

def main() -> None:
    if config.BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        raise ValueError(
            "\n\n❌  Будь ласка, вкажіть BOT_TOKEN у файлі config.py перед запуском бота.\n"
            "   Отримайте токен, написавши @BotFather у Telegram.\n"
        )

    app = Application.builder().token(config.BOT_TOKEN).build()

    # ── Обробник розмов (запис + пошук) ──────────────────────
    conv = ConversationHandler(
        entry_points=[
            CommandHandler("start",    start),
            CommandHandler("book",     cmd_book),
            CallbackQueryHandler(main_menu_callback, pattern=r"^(main_menu|search|book|doctors|dept_|services|hours|faqs|branches_dnipro|branches_samar)$"),
        ],
        states={
            MAIN_MENU: [
                CallbackQueryHandler(book_get_dept,   pattern=r"^bookdept_"),
                CallbackQueryHandler(book_get_doctor, pattern=r"^bookdoc_"),
                CallbackQueryHandler(main_menu_callback),
            ],
            SEARCH_QUERY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search),
                CallbackQueryHandler(book_get_dept,   pattern=r"^bookdept_"),
                CallbackQueryHandler(main_menu_callback),
            ],
            BOOK_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, book_get_name),
                CallbackQueryHandler(book_get_dept,   pattern=r"^bookdept_"),
            ],
            BOOK_PHONE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, book_get_phone),
                CallbackQueryHandler(book_get_dept,   pattern=r"^bookdept_"),
            ],
            BOOK_DEPT: [
                CallbackQueryHandler(book_get_dept,   pattern=r"^bookdept_"),
            ],
            BOOK_DOCTOR: [
                CallbackQueryHandler(book_get_doctor, pattern=r"^bookdoc_"),
            ],
            BOOK_DATE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, book_get_date),
            ],
            BOOK_REASON: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, book_get_reason),
            ],
            BOOK_CONFIRM: [
                CallbackQueryHandler(book_confirm, pattern=r"^confirm_"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
        allow_reentry=True,
    )

    app.add_handler(conv)

    # ── Команди-скорочення ────────────────────────────────────
    app.add_handler(CommandHandler("help",     help_command))
    app.add_handler(CommandHandler("doctors",  cmd_doctors))
    app.add_handler(CommandHandler("services", cmd_services))
    app.add_handler(CommandHandler("hours",    cmd_hours))
    app.add_handler(CommandHandler("faqs",     cmd_faqs))

    # ── Необроблені повідомлення ─────────────────────────────
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, unknown_message)
    )

    logger.info(f"🤖 Бот {config.CLINIC_NAME} запущено. Для зупинки натисніть Ctrl+C.")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    import asyncio
    asyncio.set_event_loop(asyncio.new_event_loop())
    main()
