import records
from records import new_id, number, parse_shamsi, shamsi

APP = "kart"
KEYS = ('cards',)


def initial():
    return {"app": APP, "cards": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)
