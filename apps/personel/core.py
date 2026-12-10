from html import escape

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "personel"
KEYS = ('templates', 'cases')
FILES = False


def initial():
    return {"app": APP, "cases": [], "templates": [
        {"id": "in", "title": "ورود", "steps": ["ساخت اکانت", "ایمیل و لایسنس Office 365", "عضویت در گروه‌ها و Teams",
         "دسترسی پوشه‌ها و SharePoint", "تحویل لپ‌تاپ و لوازم", "تنظیم MFA", "آموزش اولیه"]},
        {"id": "out", "title": "خروج", "steps": ["غیرفعال کردن اکانت", "خروج از همه‌ی نشست‌ها", "انتقال ایمیل و فایل‌ها",
         "حذف از گروه‌ها", "آزاد کردن لایسنس", "تحویل گرفتن لپ‌تاپ و لوازم", "حذف دسترسی VPN و Wi-Fi"]}]}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def new_case(template, person, when):
    return {"id": new_id(), "person": person, "kind": template["title"], "date": when,
            "steps": [{"title": s, "done": False} for s in template["steps"]]}


def progress(case):
    return sum(s["done"] for s in case["steps"]) / len(case["steps"]) if case["steps"] else 0


def report(case):
    rows = "".join(f"<li>{'☑' if s['done'] else '☐'} {escape(s['title'])}</li>" for s in case["steps"])
    return ('<!doctype html><html dir="rtl" lang="fa"><meta charset="utf-8"><body style="font-family:Tahoma">'
            f"<h2>{escape(case['kind'])}: {escape(case['person'])}</h2><p>{shamsi(case['date'])}</p>"
            f'<ul style="list-style:none;line-height:2">{rows}</ul><p>امضای تحویل‌دهنده: ........ امضای تحویل‌گیرنده: ........</p>'
            "</body></html>").encode("utf-8")
