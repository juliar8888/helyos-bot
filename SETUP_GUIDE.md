# Medical Center Telegram Bot — Setup Guide

## What This Bot Does

- **📅 Book appointments** — Patients fill in a 6-step form (name, phone, department, doctor, preferred date, reason). The request is saved to `appointments.csv` and you receive a Telegram notification instantly.
- **🔍 Search** — Keyword search across doctors, services, and FAQs.
- **👨‍⚕️ Browse Doctors** — By department, with availability and languages.
- **🏥 Services** — Full list of treatments and procedures.
- **🕐 Hours & Location** — Opening times, address, phone, map link.
- **❓ FAQs** — Common patient questions answered automatically.

---

## Step 1 — Create Your Telegram Bot

1. Open Telegram and search for **@BotFather**.
2. Start a chat and send: `/newbot`
3. Choose a display name (e.g. `HealthFirst Medical Center`).
4. Choose a username — must end in `bot` (e.g. `healthfirst_clinic_bot`).
5. BotFather will reply with your **Bot Token** — it looks like:
   ```
   7412365890:AAGkdjfHJDFhdjsf83hfHJDFHJsdf-abc123
   ```
6. Copy and keep it safe — you'll need it in Step 3.

---

## Step 2 — Get Your Admin Telegram Chat ID (optional but recommended)

This allows the bot to send you a Telegram message every time a patient submits an appointment.

1. Open Telegram and search for **@userinfobot**.
2. Send `/start` — it will reply with your user info.
3. Copy the **Id** number (e.g. `987654321`).

---

## Step 3 — Configure the Bot

Open `config.py` and fill in your details:

```python
BOT_TOKEN      = "7412365890:AAGkdjfHJDFhdjsf83hfHJDFHJsdf-abc123"  # from BotFather
ADMIN_CHAT_ID  = 987654321       # your Telegram user ID (or None to disable)
CLINIC_NAME    = "HealthFirst Medical Center"
CLINIC_PHONE   = "+1 (800) 123-4567"
```

---

## Step 4 — Add Your Real Clinic Data

Open `medical_data.py` and replace the sample data with your real information:

| Section      | What to update                                      |
|--------------|-----------------------------------------------------|
| `DEPARTMENTS`| List of your departments                            |
| `DOCTORS`    | Each doctor's name, specialty, availability, languages |
| `SERVICES`   | Your services grouped by category                   |
| `HOURS`      | Your actual opening hours                           |
| `LOCATION`   | Address, phone, email, website, Google Maps link    |
| `FAQS`       | Common questions your patients ask                  |

---

## Step 5 — Install Python Dependencies

Make sure you have **Python 3.10 or newer** installed.

Open a terminal in the bot folder and run:

```bash
pip install -r requirements.txt
```

---

## Step 6 — Run the Bot

```bash
python bot.py
```

You should see:
```
🤖 HealthFirst Medical Center bot is running. Press Ctrl+C to stop.
```

Now open Telegram, search for your bot's username, and send `/start`.

---

## Step 7 — Keep the Bot Running (Optional)

To run the bot in the background on a server or PC, you can use one of these methods:

**Linux/macOS — using `screen`:**
```bash
screen -S medbot
python bot.py
# Press Ctrl+A then D to detach
```

**Windows — as a background process:**
```cmd
pythonw bot.py
```

**Free cloud hosting (recommended):**
- [Railway.app](https://railway.app) — free tier, deploy in 5 minutes
- [Render.com](https://render.com) — free tier background worker
- [PythonAnywhere.com](https://www.pythonanywhere.com) — free tier

---

## Viewing Appointment Requests

All appointment requests are saved to `appointments.csv` in the same folder.
You can open it with Excel or Google Sheets.

Columns: `id`, `submitted_at`, `name`, `phone`, `department`, `doctor`,
`preferred_date`, `reason`, `telegram_user`, `status`

The `status` field defaults to `pending`. You can manually update it to
`confirmed` or `cancelled` after calling the patient.

---

## Available Bot Commands

| Command      | Description                    |
|--------------|--------------------------------|
| `/start`     | Show the main menu             |
| `/book`      | Start appointment booking      |
| `/doctors`   | Browse doctors by department   |
| `/services`  | View all services              |
| `/hours`     | Working hours & location       |
| `/faqs`      | Frequently asked questions     |
| `/cancel`    | Cancel the current action      |
| `/help`      | Show command list              |

---

## Project File Structure

```
medical_telegram_bot/
├── bot.py                  ← Main bot (run this)
├── config.py               ← Your token & clinic name (edit this)
├── medical_data.py         ← Doctors, services, FAQs (edit this)
├── appointments_manager.py ← CSV saving logic (no changes needed)
├── requirements.txt        ← Python dependencies
├── SETUP_GUIDE.md          ← This guide
└── appointments.csv        ← Auto-created when first appointment is submitted
```

---

## Need Help?

If you need to connect the bot to a live appointment system (e.g. a booking API
or a database), this bot is structured to make that straightforward — just update
the `save_appointment()` function in `appointments_manager.py` to call your API
instead of (or in addition to) saving to CSV.
