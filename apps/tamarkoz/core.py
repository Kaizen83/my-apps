import csv
import io
import json
import uuid
from datetime import datetime, timedelta

KEYS = ('tasks', 'sessions', 'running')
APP = "tamarkoz"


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


def start(data, task_id, now):
    stop(data, now)
    data["running"] = [{"task": task_id, "start": now.isoformat(timespec="seconds")}]


def stop(data, now):
    for run in data["running"]:
        seconds = int((now - datetime.fromisoformat(run["start"])).total_seconds())
        if seconds > 0:
            data["sessions"].insert(0, {"id": new_id(), "task": run["task"], "start": run["start"], "seconds": seconds})
    data["running"] = []


def total(data, task_id, since):
    """Seconds spent on a task in sessions that started on or after the given date."""
    return sum(s["seconds"] for s in data["sessions"]
               if s["task"] == task_id and datetime.fromisoformat(s["start"]).date() >= since)


def week_start(today):
    return today - timedelta(days=(today.weekday() + 2) % 7)  # Saturday


def human(seconds):
    return f"{seconds // 3600}:{seconds % 3600 // 60:02d}"


def report(data):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["کار", "شروع", "دقیقه"])
    names = {t["id"]: t["title"] for t in data["tasks"]}
    safe = lambda s: "'" + s if s.startswith(("=", "+", "-", "@")) else s
    for s in data["sessions"]:
        writer.writerow([safe(names.get(s["task"], "حذف‌شده")), s["start"], round(s["seconds"] / 60, 1)])
    return out.getvalue().encode("utf-8-sig")
