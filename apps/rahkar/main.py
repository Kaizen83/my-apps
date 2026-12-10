import flet as ft

import core
import files
from appbase import App, box, heading, muted

FIELDS = (("title", "عنوان"), ("problem", "مشکل"), ("cause", "علت"), ("fix", "راه‌حل"), ("tags", "برچسب‌ها"))


def main(page: ft.Page):
    app = App(page, "rahkar", "بانک راه‌حل")
    state = {"q": "", "open": None}
    results = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def edit(item=None):
        inputs = {k: ft.TextField(label=label, value=(item or {}).get(k, ""), multiline=k in ("problem", "cause", "fix"),
                                  max_lines=6) for k, label in FIELDS}

        def ok():
            values = {k: f.value.strip() for k, f in inputs.items()}
            if not values["title"] or not values["fix"]:
                raise ValueError("عنوان و راه‌حل لازم است")
            if item:
                item.update(values)
            else:
                new = {"id": core.new_id(), "files": [], **values}
                app.data["items"].append(new)
                state["open"] = new["id"]

        app.form("ویرایش" if item else "راه‌حل جدید", list(inputs.values()), ok)

    def open_item(item_id):
        def click(_):
            state["open"] = item_id
            app.render()

        return click

    def detail(item):
        async def copy(_):
            await ft.Clipboard().set(f"{item['title']}\n\n{item['fix']}")
            app.toast("کپی شد")

        def delete(_):
            def apply():
                files.remove(app, item)
                app.data["items"].remove(item)
                state["open"] = None
                app.commit()

            app.confirm("راه‌حل و عکس‌هایش حذف شود؟", apply)

        out = [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=open_item(None)), heading(item["title"])]
        out += [box(muted(label), ft.Text(item[k], selectable=True)) for k, label in FIELDS[1:] if item.get(k)]
        out += [files.strip(app, item),
                ft.Row([ft.FilledButton("کپی راه‌حل", on_click=copy), ft.OutlinedButton("ویرایش", on_click=lambda _: edit(item)),
                        ft.TextButton("حذف", on_click=delete)], wrap=True)]
        return out

    def fill():
        results.controls = [box(ft.Text(i["title"]), muted(i.get("tags") or i.get("problem", "")[:80]), on_click=open_item(i["id"]))
                            for i in core.find(app.data["items"], state["q"])[:100]]

    def view():
        item = next((i for i in app.data["items"] if i["id"] == state["open"]), None)
        if item:
            return detail(item)

        def search(e):
            state["q"] = e.control.value
            fill()
            page.update()

        fill()
        return [heading("بانک راه‌حل", "+ راه‌حل", lambda _: edit()),
                ft.TextField(label="جستجو", value=state["q"], on_change=search), results]

    app.start([(ft.Icons.MENU_BOOK, "راه‌حل‌ها", view)])


ft.run(main, assets_dir="assets")
