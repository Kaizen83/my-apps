"""Helpers shared by the record based apps."""
import json
import re
import uuid
from datetime import date

import jdatetime

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
FILE_NAME = re.compile(r"[0-9a-f]{32}\.[a-z0-9]{1,5}")


def new_id():
    return uuid.uuid4().hex[:10]


def number(text):
    s = str(text or "").translate(DIGITS).replace(",", "").replace("٬", "").strip()
    return int(s) if s.isdigit() else 0


def shamsi(iso):
    return jdatetime.date.fromgregorian(date=date.fromisoformat(iso)).strftime("%Y/%m/%d")


def parse_shamsi(text):
    try:
        y, m, d = (int(x) for x in str(text).translate(DIGITS).strip().split("/"))
        return jdatetime.date(y, m, d).togregorian().isoformat()
    except (ValueError, TypeError):
        raise ValueError("تاریخ را مثل 1405/09/18 بنویسید")


def check(text, app, keys):
    data = json.loads(text)
    if not (isinstance(data, dict) and data.get("app") == app
            and all(isinstance(data.get(k), list) and all(isinstance(x, dict) for x in data[k]) for k in keys)):
        raise ValueError("invalid backup")
    for key in keys:
        for row in data[key]:
            # attachment names become file paths, so only our own format is accepted
            if not all(isinstance(f, str) and FILE_NAME.fullmatch(f) for f in row.get("files", [])):
                raise ValueError("invalid backup")
    return data
