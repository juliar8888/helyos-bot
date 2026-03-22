# ============================================================
#  appointments_manager.py
#  Saves appointment requests to a CSV file.
# ============================================================

import csv
import os
import logging
from datetime import datetime
import config

logger = logging.getLogger(__name__)

FIELDS = [
    "id",
    "submitted_at",
    "name",
    "phone",
    "department",
    "doctor",
    "preferred_date",
    "reason",
    "telegram_user",
    "status",
]


def _next_id() -> int:
    """Return the next sequential appointment ID."""
    if not os.path.exists(config.APPOINTMENTS_FILE):
        return 1
    with open(config.APPOINTMENTS_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return 1
    return max(int(r["id"]) for r in rows) + 1


def save_appointment(data: dict) -> int:
    """
    Save an appointment request to the CSV file.
    Returns the new appointment ID.
    """
    appt_id = _next_id()
    file_exists = os.path.exists(config.APPOINTMENTS_FILE)

    row = {
        "id":             appt_id,
        "submitted_at":   datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "name":           data.get("name", ""),
        "phone":          data.get("phone", ""),
        "department":     data.get("department", ""),
        "doctor":         data.get("doctor", ""),
        "preferred_date": data.get("preferred_date", ""),
        "reason":         data.get("reason", ""),
        "telegram_user":  data.get("telegram_user", ""),
        "status":         "pending",   # pending | confirmed | cancelled
    }

    with open(config.APPOINTMENTS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

    logger.info(f"Appointment #{appt_id} saved for {row['name']} ({row['phone']})")
    return appt_id


def get_all_appointments() -> list[dict]:
    """Return all appointments as a list of dicts."""
    if not os.path.exists(config.APPOINTMENTS_FILE):
        return []
    with open(config.APPOINTMENTS_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def update_status(appt_id: int, new_status: str) -> bool:
    """Update the status of an appointment (e.g. 'confirmed', 'cancelled')."""
    if not os.path.exists(config.APPOINTMENTS_FILE):
        return False

    rows = get_all_appointments()
    updated = False
    for row in rows:
        if int(row["id"]) == appt_id:
            row["status"] = new_status
            updated = True

    if updated:
        with open(config.APPOINTMENTS_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    return updated
