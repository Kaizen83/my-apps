import records
from records import new_id, number, parse_shamsi, shamsi

APP = "varzesh"
KEYS = ('plans', 'sessions')
SAMPLE = "اسکات | 3 | 12 | 0 | 60\nشنا سوئدی | 3 | 10 | 0 | 60"


def initial():
    return {"app": APP, "sessions": [], "plans": [{"id": new_id(), "name": "نمونه", "exercises": parse_exercises(SAMPLE)}]}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def parse_exercises(text):
    """One per line: name | sets | reps | weight kg | rest seconds"""
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split("|")] + ["", "", "", ""]
        sets, reps = number(parts[1]) or 3, number(parts[2]) or 10
        if not parts[0] or sets > 20:
            raise ValueError("هر خط: نام | ست | تکرار | وزنه | استراحت")
        rows.append({"name": parts[0], "sets": sets, "reps": reps, "weight": number(parts[3]), "rest": min(number(parts[4]) or 60, 600)})
    if not rows:
        raise ValueError("حداقل یک حرکت")
    return rows


def format_exercises(rows):
    return chr(10).join(f"{e['name']} | {e['sets']} | {e['reps']} | {e['weight']} | {e['rest']}" for e in rows)


def totals(plan, done):
    """done: sets finished per exercise. Returns (sets, repetitions, lifted kg)."""
    sets = sum(done)
    reps = sum(d * e["reps"] for d, e in zip(done, plan["exercises"]))
    volume = sum(d * e["reps"] * e["weight"] for d, e in zip(done, plan["exercises"]))
    return sets, reps, volume
