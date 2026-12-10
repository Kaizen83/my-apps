"""Small helpers shared by the newer apps."""
import csv
import io

import flet as ft

import records


def field(label, value="", **kw):
    return ft.TextField(label=label, value=str(value or ""), **kw)


def area(label, value="", lines=4):
    return ft.TextField(label=label, value=str(value or ""), multiline=True, min_lines=lines, max_lines=lines + 6)


def need(value, message):
    if not value:
        raise ValueError(message)
    return value


def delete_button(app, items, item, after=None, note="حذف شود؟"):
    def apply():
        items.remove(item)
        if after:
            after()
        app.commit()

    return ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=lambda _: app.confirm(note, apply))


def csv_bytes(rows):
    """CSV for Excel; text that looks like a formula stays text."""
    out = io.StringIO()
    safe = lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
    csv.writer(out).writerows([[safe(v) for v in row] for row in rows])
    return out.getvalue().encode("utf-8-sig")


def today_text():
    from datetime import date
    return records.shamsi(date.today().isoformat())
