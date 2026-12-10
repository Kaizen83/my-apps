from urllib.parse import quote

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "safar"
KEYS = ('trips',)
FILES = False


def initial():
    return {"app": APP, "trips": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)

GEAR = ("کلاه و دستکش", "کاپشن و محافظ‌ها", "لباس بارانی", "مدارک و بیمه", "کیت پنچرگیری و پمپ", "آچار و ابزار",
        "کمک‌های اولیه", "آب و خوراکی", "پاوربانک و نگهدارنده گوشی", "بررسی روغن، زنجیر، ترمز و لاستیک")


def fuel_liters(trip):
    return trip["km"] * trip["per100"] / 100


def spent(trip):
    return sum(e["amount"] for e in trip["expenses"])


def map_url(trip):
    stops = [s.strip() for s in trip["route"].splitlines() if s.strip()]
    return "https://www.google.com/maps/dir/" + "/".join(quote(s, safe="") for s in stops) if len(stops) > 1 else ""
