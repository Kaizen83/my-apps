from datetime import date

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "madarek"
KEYS = ('docs',)
FILES = True


def initial():
    return {"app": APP, "docs": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def days_left(doc, today=None):
    if not doc.get("expiry"):
        return None
    return (date.fromisoformat(doc["expiry"]) - (today or date.today())).days
