import json
import re
import uuid

KEYS = ('notes',)
APP = "ideh"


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


def tags(text):
    return list(dict.fromkeys(re.findall(r"#([\w\u200c]+)", text)))


def find(notes, query="", tag=None):
    q = query.lower()
    rows = [n for n in notes if q in n["text"].lower() and (tag is None or tag in tags(n["text"]))]
    return sorted(rows, key=lambda n: (n["pinned"], n["created"]), reverse=True)
