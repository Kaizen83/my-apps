import csv
import io
import json
import uuid

KEYS = ('people', 'entries')
APP = "hesab"


def new_id():
    return uuid.uuid4().hex[:10]


def initial():
    return {"app": APP, **{k: [] for k in KEYS}}


def parse_backup(text):
    data = json.loads(text)
    if not (isinstance(data, dict) and data.get("app") == APP
            and all(isinstance(data.get(k), list) and all(isinstance(x, dict) for x in data[k]) for k in KEYS)):
        raise ValueError("invalid backup")
    return data

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def number(text):
    s = str(text or "").translate(DIGITS).replace(",", "").replace("٬", "").strip()
    return int(s) if s.isdigit() else 0


def balance(data, person_id):
    """Positive: they owe me. Negative: I owe them."""
    return sum(e["amount"] for e in data["entries"] if e["person"] == person_id)


def report(data):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["نام", "تاریخ", "مبلغ", "شرح"])
    names = {p["id"]: p["name"] for p in data["people"]}
    safe = lambda s: "'" + s if s.startswith(("=", "+", "-", "@")) else s
    for e in data["entries"]:
        writer.writerow([safe(names.get(e["person"], "")), e["date"], e["amount"], safe(e["note"])])
    return out.getvalue().encode("utf-8-sig")
