from html import escape

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "jalase"
KEYS = ('meetings',)


def initial():
    return {"app": APP, "meetings": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def email(meeting):
    """Follow-up email: (subject, body)."""
    lines = ["با سلام و احترام،", f"خلاصه‌ی جلسه‌ی «{meeting['title']}» در تاریخ {shamsi(meeting['date'])}:", ""]
    if meeting["notes"]:
        lines += ["تصمیم‌ها:", meeting["notes"], ""]
    if meeting["actions"]:
        lines.append("اقدام‌ها:")
        for i, a in enumerate(meeting["actions"], 1):
            due = f" — موعد {shamsi(a['due'])}" if a.get("due") else ""
            lines.append(f"{i}. {a['what']} — مسئول: {a['owner']}{due}" + (" (انجام شد)" if a["done"] else ""))
        lines.append("")
    lines.append("با تشکر")
    return f"صورت‌جلسه: {meeting['title']} ({shamsi(meeting['date'])})", chr(10).join(lines)


def html(meeting):
    subject, body = email(meeting)
    return ('<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><body style="font-family:Tahoma;max-width:700px;margin:auto">'
            f"<h2>{escape(subject)}</h2><p>حاضران: {escape(meeting['attendees'])}</p>"
            f'<div style="white-space:pre-wrap;line-height:2">{escape(body)}</div></body></html>').encode("utf-8")
