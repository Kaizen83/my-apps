from datetime import datetime

import records
from records import new_id

APP = "clipyar"
KEYS = ('clips',)
SYNC = False


def initial():
    return {"app": APP, "clips": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)

LIMIT = 200


def add(data, text):
    """Newest first, no duplicates, pinned items are never dropped. True if changed."""
    if not text or not text.strip() or len(text) > 20000:
        return False
    old = next((c for c in data["clips"] if c["text"] == text), None)
    if old:
        data["clips"].remove(old)
    data["clips"].insert(0, {"id": new_id(), "text": text, "pinned": bool(old and old["pinned"]),
                             "time": datetime.now().isoformat(timespec="seconds")})
    for clip in [c for c in data["clips"] if not c["pinned"]][LIMIT:]:
        data["clips"].remove(clip)
    return True
