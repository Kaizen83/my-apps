"""Home maintenance: recurring jobs, bills and contacts (no UI)."""
import json
import uuid
from datetime import date, datetime, timedelta, timezone

import jdatetime

KEYS = ("items", "costs", "contacts")
APP = "khaneyar"
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def new_id():
    return uuid.uuid4().hex[:10]


def number(text):
    s = str(text or "").translate(DIGITS).replace(",", "").replace("٬", "").strip()
    return int(s) if s.isdigit() else 0


def shamsi(iso):
    return jdatetime.date.fromgregorian(date=date.fromisoformat(iso)).strftime("%Y/%m/%d")


def parse_shamsi(text):
    y, m, d = (int(x) for x in str(text).translate(DIGITS).strip().split("/"))
    return jdatetime.date(y, m, d).togregorian().isoformat()


def initial():
    jobs = (("سرویس کولر", 365), ("سرویس پکیج", 365), ("تعویض فیلتر تصفیه آب", 180),
            ("قبض برق", 30), ("قبض گاز", 30), ("قبض آب", 60), ("تمدید بیمه خانه", 365))
    # no dates yet: the user sets the real next date of each job
    return {"app": APP, "items": [{"id": new_id(), "title": t, "every": n, "due": None} for t, n in jobs],
            "costs": [], "contacts": []}


def done(data, item, amount, today):
    data["costs"].insert(0, {"id": new_id(), "title": item["title"], "amount": amount, "date": today.isoformat()})
    item["due"] = (today + timedelta(days=item["every"])).isoformat()


def year_total(data, today):
    year = jdatetime.date.fromgregorian(date=today).year
    return sum(c["amount"] for c in data["costs"] if shamsi(c["date"]).startswith(f"{year}/"))


def ics_bytes(item):
    d = date.fromisoformat(item["due"])
    title = item["title"].replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//khaneyar//FA", "BEGIN:VEVENT",
             f"UID:{item['id']}-{d:%Y%m%d}@khaneyar", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
             f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
             f"SUMMARY:{title}", "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", f"DESCRIPTION:{title}",
             "END:VALARM", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines).encode("utf-8")


def parse_backup(text):
    data = json.loads(text)
    if not (isinstance(data, dict) and data.get("app") == APP and all(isinstance(data.get(k), list) for k in KEYS)):
        raise ValueError("invalid backup")
    return data
