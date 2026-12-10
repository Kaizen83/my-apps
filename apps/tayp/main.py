import random
import time
from datetime import datetime

import flet as ft

import core
from appbase import GREEN, App, box, heading, muted
from ui import area, delete_button


def main(page: ft.Page):
    app = App(page, "tayp", "تمرین تایپ")
    state = {"lang": "fa", "text": None, "start": None}
    typed = ft.TextField(multiline=True, min_lines=3, max_lines=6, label="این‌جا تایپ کنید", autocorrect=False, enable_suggestions=False)
    result = ft.Text("", size=22, color=GREEN)

    def changed(_):
        if state["start"] is None and typed.value:
            state["start"] = time.monotonic()

    def next_text(_=None):
        choices = [t["text"] for t in app.data["texts"] if t["lang"] == state["lang"] and t["text"] != state["text"]]
        state.update(text=random.choice(choices) if choices else state["text"], start=None)
        typed.value, result.value = "", ""
        typed.rtl = state["lang"] == "fa"
        app.render()

    def finish(_):
        if state["start"] is None or not state["text"]:
            return
        wpm, accuracy = core.score(state["text"], typed.value.strip(), time.monotonic() - state["start"])
        app.data["results"].insert(0, {"id": core.new_id(), "lang": state["lang"], "wpm": wpm, "accuracy": accuracy,
                                       "time": datetime.now().isoformat(timespec="minutes")})
        app.save()
        state["start"] = None
        result.value = f"{wpm} کلمه در دقیقه، دقت {accuracy}٪"
        page.update()

    def language(e):
        state["lang"] = e.control.value
        state["text"] = None
        next_text()

    typed.on_change = changed

    def practice_view():
        if state["text"] is None:
            choices = [t["text"] for t in app.data["texts"] if t["lang"] == state["lang"]]
            state["text"] = random.choice(choices) if choices else None
        persian = state["lang"] == "fa"
        return [heading("تمرین تایپ"),
                ft.Dropdown(value=state["lang"], on_select=language, options=[ft.DropdownOption(key="fa", text="فارسی"), ft.DropdownOption(key="en", text="English")]),
                box(ft.Text(state["text"] or "متنی نیست", size=19, rtl=persian)), typed,
                ft.Row([ft.FilledButton("پایان", on_click=finish), ft.OutlinedButton("متن بعدی", on_click=next_text)]), result]

    def history_view():
        def add(_):
            text = area("متن تمرین")

            def ok():
                value = " ".join(text.value.split())
                if len(value) < 10:
                    raise ValueError("متن خیلی کوتاه است")
                persian = any("؀" <= c <= "ۿ" for c in value)
                app.data["texts"].append({"id": core.new_id(), "lang": "fa" if persian else "en", "text": value})

            app.form("متن جدید", [text], ok)

        rows = app.data["results"]
        best = {lang: max((r["wpm"] for r in rows if r["lang"] == lang and r["accuracy"] >= 90), default=0) for lang in ("fa", "en")}
        return [heading("پیشرفت", "+ متن", add), box(ft.Text(f"رکورد فارسی: {best['fa']}  |  انگلیسی: {best['en']}"), muted("با دقت حداقل ۹۰٪")),
                *[box(ft.Row([ft.Column([ft.Text(f"{r['wpm']} کلمه، دقت {r['accuracy']}٪"), muted(r["time"].replace("T", " "))], expand=True, spacing=0),
                              delete_button(app, rows, r)])) for r in rows[:60]]]

    app.start([(ft.Icons.KEYBOARD, "تمرین", practice_view), (ft.Icons.TRENDING_UP, "پیشرفت", history_view)])


ft.run(main, assets_dir="assets")
