import records
from records import new_id

APP = "prompter"
KEYS = ('scripts',)


def initial():
    return {"app": APP, "scripts": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)
