import records
from records import new_id, number, parse_shamsi, shamsi

APP = "rahkar"
KEYS = ('items',)
FILES = True


def initial():
    return {"app": APP, "items": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def find(items, query):
    words = query.lower().split()
    return [i for i in reversed(items)
            if all(w in " ".join(i.get(k, "") for k in ("title", "problem", "cause", "fix", "tags")).lower() for w in words)]
