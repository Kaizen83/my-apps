import records
from records import new_id, number, parse_shamsi, shamsi

APP = "ghaza"
KEYS = ('recipes', 'week', 'checked')
DAYS = ("شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه")
SEED = (("املت", "تخم‌مرغ | 4 عدد\nگوجه | 3 عدد\nروغن | 2 قاشق", "گوجه را تفت دهید و تخم‌مرغ را اضافه کنید."),
        ("عدس‌پلو", "برنج | 3 پیمانه\nعدس | 1 پیمانه\nپیاز | 2 عدد\nروغن | 4 قاشق", "عدس را نیم‌پز کنید و با برنج دم کنید."),
        ("سوپ جو", "جو | 1 پیمانه\nهویج | 2 عدد\nپیاز | 1 عدد", "همه را آرام بپزید."))


def initial():
    return {"app": APP, "week": [], "checked": [], "recipes": [{"id": new_id(), "name": n, "ingredients": i, "steps": s} for n, i, s in SEED]}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def shopping(data):
    """Ingredients of the planned meals; equal name and unit are added together."""
    recipes = {r["id"]: r for r in data["recipes"]}
    amounts, loose = {}, {}
    for slot in data["week"]:
        for line in recipes.get(slot["recipe"], {}).get("ingredients", "").splitlines():
            name, _, amount = (p.strip() for p in line.partition("|"))
            if not name:
                continue
            text = amount.translate(records.DIGITS).replace("٫", ".")
            first, _, unit = text.partition(" ")
            try:
                amounts[(name, unit.strip())] = amounts.get((name, unit.strip()), 0) + float(first)
            except ValueError:
                loose.setdefault(name, []).append(amount)
    items = [f"{n}: {v:g} {u}".strip() for (n, u), v in amounts.items()]
    items += [f"{n}: {'، '.join(a)}" if any(a) else n for n, a in loose.items()]
    return sorted(items)
