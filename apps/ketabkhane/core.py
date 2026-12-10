import records
from records import new_id, number, parse_shamsi, shamsi

APP = "ketabkhane"
KEYS = ('items',)


def initial():
    return {"app": APP, "items": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)
