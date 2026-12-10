import csv
import io
import re
import zipfile
from html import escape

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "emza"
KEYS = ('people',)
FILES = False


def initial():
    return {"app": APP, "people": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)

FIELDS = (("name", "نام و نام خانوادگی"), ("title", "سمت"), ("department", "واحد"), ("company", "سازمان"),
          ("phone", "تلفن"), ("mobile", "موبایل"), ("email", "ایمیل"), ("website", "وب‌سایت"))


def html(person, color="#1f4e79", rtl=False):
    v = {k: escape(person.get(k, "").strip()) for k, _ in FIELDS}
    labels = ("تلفن", "موبایل", "ایمیل", "وب") if rtl else ("T", "M", "E", "W")
    lines = [f'<b style="font-size:12pt;color:{color}">{v["name"]}</b>']
    sub = " | ".join(x for x in (v["title"], v["department"]) if x)
    lines += [x for x in (sub, f'<b>{v["company"]}</b>' if v["company"] else "") if x]
    for label, key in zip(labels, ("phone", "mobile", "email", "website")):
        if v[key]:
            lines.append(f'<span style="color:{color}">{label}:</span> <span dir="ltr">{v[key]}</span>')
    side = "right" if rtl else "left"
    return (f'<!doctype html><html><meta charset="utf-8"><body><table cellpadding="0" cellspacing="0" dir="{"rtl" if rtl else "ltr"}" '
            f'style="font-family:Tahoma,Arial,sans-serif;font-size:10pt;color:#333"><tr><td style="border-{side}:3px solid {color};'
            f'padding-{side}:10px;line-height:1.6">' + "<br>".join(lines) + "</td></tr></table></body></html>")


def from_csv(raw):
    """Header row uses the English field names: name,title,department,company,phone,mobile,email,website."""
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    people = []
    for row in rows:
        clean = {str(k).strip().lower(): (v or "").strip() for k, v in row.items() if k and isinstance(v, (str, type(None)))}
        if clean.get("name"):
            people.append({"id": new_id(), **{k: clean.get(k, "") for k, _ in FIELDS}})
    return people


def all_zip(people, color, rtl):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for i, p in enumerate(people, 1):
            safe = re.sub(r"[^\w -]", "", p["name"]).strip() or "signature"
            z.writestr(f"{i:03d} {safe}.htm", html(p, color, rtl))
    return out.getvalue()
