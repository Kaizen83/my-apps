from datetime import date, datetime, timedelta, timezone

import jdatetime

import records
from records import new_id, number, parse_shamsi, shamsi

APP = "monasebat"
KEYS = ('events',)
FILES = False


def initial():
    return {"app": APP, "events": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def in_year(event, year):
    """The occasion in a given Shamsi year (30 Esfand falls on 29 in non-leap years)."""
    day = event["day"]
    while True:
        try:
            return jdatetime.date(year, event["month"], day).togregorian()
        except ValueError:
            if day <= 28:
                raise
            day -= 1


def next_date(event, today):
    year = jdatetime.date.fromgregorian(date=today).year
    when = in_year(event, year)
    return when if when >= today else in_year(event, year + 1)


def years(event, when):
    return jdatetime.date.fromgregorian(date=when).year - event["year"] if event.get("year") else None


def ics_bytes(events, today, count=5):
    """Shamsi dates move in the Gregorian calendar, so each year is its own event."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//monasebat//FA"]
    for e in events:
        first = jdatetime.date.fromgregorian(date=next_date(e, today)).year
        title = e["title"].replace(chr(92), chr(92) * 2).replace(",", chr(92) + ",").replace(";", chr(92) + ";")
        for year in range(first, first + count):
            d = in_year(e, year)
            lines += ["BEGIN:VEVENT", f"UID:{e['id']}-{year}@monasebat", f"DTSTAMP:{stamp}",
                      f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                      f"SUMMARY:{title}", "BEGIN:VALARM", "TRIGGER:-PT15H", "ACTION:DISPLAY", f"DESCRIPTION:{title}",
                      "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return (chr(13) + chr(10)).join(lines).encode("utf-8")
