from datetime import datetime

import flet as ft

import core
from appbase import App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "ideh", "ایده‌نگار")
    state = {"q": "", "tag": None}
    results = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    quick = ft.TextField(label="ایده یا یادداشت؛ برچسب با #", multiline=True, min_lines=2, max_lines=6)

    def add(_):
        if not quick.value.strip():
            return
        app.data["notes"].append({"id": core.new_id(), "text": quick.value.strip(), "pinned": False,
                                  "created": datetime.now().isoformat(timespec="seconds")})
        quick.value = ""
        app.commit()

    def edit(note):
        field = ft.TextField(label="متن", value=note["text"], multiline=True, min_lines=4, max_lines=12)

        def ok():
            if not field.value.strip():
                raise ValueError("متن خالی است")
            note["text"] = field.value.strip()

        def delete(_):
            app.close()

            def apply():
                app.data["notes"].remove(note)
                app.commit()

            app.confirm("حذف شود؟", apply)

        app.form("ویرایش", [field], ok, [ft.TextButton("حذف", on_click=delete)])

    def card(note):
        def pin(_):
            note["pinned"] = not note["pinned"]
            app.commit()

        async def copy(_):
            await ft.Clipboard().set(note["text"])
            app.toast("کپی شد")

        return box(ft.Text(note["text"]), ft.Row([
            muted(note["created"][:10]),
            ft.Row([ft.IconButton(ft.Icons.PUSH_PIN if note["pinned"] else ft.Icons.PUSH_PIN_OUTLINED, on_click=pin),
                    ft.IconButton(ft.Icons.COPY, on_click=copy),
                    ft.IconButton(ft.Icons.EDIT, on_click=lambda _: edit(note))])],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN))

    def fill():
        results.controls = [card(n) for n in core.find(app.data["notes"], state["q"], state["tag"])[:100]]

    def view():
        def search(e):
            state["q"] = e.control.value
            fill()
            page.update()

        def choose(tag):
            def click(_):
                state["tag"] = None if state["tag"] == tag else tag
                app.render()

            return click

        every = list(dict.fromkeys(t for n in app.data["notes"] for t in core.tags(n["text"])))
        if state["tag"] not in every:
            state["tag"] = None
        fill()
        chips = ft.Row([(ft.FilledButton if t == state["tag"] else ft.OutlinedButton)(f"#{t}", on_click=choose(t))
                        for t in every], wrap=True)
        return [heading("ایده‌نگار"), quick, ft.FilledButton("ثبت", on_click=add),
                ft.TextField(label="جستجو", value=state["q"], on_change=search), chips, results]

    app.start([(ft.Icons.LIGHTBULB, "یادداشت‌ها", view)])


ft.run(main, assets_dir="assets")
