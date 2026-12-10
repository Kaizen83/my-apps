import flet as ft

import core
from appbase import AMBER, App, box, heading, muted
from ui import area, csv_bytes, delete_button, field, need, today_text

KINDS = {"book": "کتاب", "film": "فیلم/سریال"}
STATUS = {"want": "می‌خواهم", "now": "در حال", "done": "تمام شد"}


def main(page: ft.Page):
    app = App(page, "ketabkhane", "کتابخانه‌ی من")
    state = {"q": "", "filter": "all"}
    results = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def choice(label, value, options):
        return ft.Dropdown(label=label, value=value, options=[ft.DropdownOption(key=k, text=t) for k, t in options.items()])

    def edit(item=None):
        v = item or {}
        kind = choice("نوع", v.get("kind", "book"), KINDS)
        title, creator = field("عنوان", v.get("title")), field("نویسنده / کارگردان", v.get("creator"))
        status = choice("وضعیت", v.get("status", "want"), STATUS)
        rating = choice("امتیاز", str(v.get("rating", 0)), {str(i): "★" * i or "بدون امتیاز" for i in range(6)})
        lent = field("امانت دست (خالی = پیش خودم)", v.get("lent_to"))
        note = area("یادداشت", v.get("note"), 3)

        def ok():
            borrower = lent.value.strip()
            values = {"kind": kind.value, "title": need(title.value.strip(), "عنوان را بنویسید"), "creator": creator.value.strip(),
                      "status": status.value, "rating": int(rating.value), "note": note.value.strip(), "lent_to": borrower,
                      "lent_date": (v.get("lent_date") if borrower == v.get("lent_to") else today_text()) if borrower else ""}
            if item:
                item.update(values)
            else:
                app.data["items"].insert(0, {"id": core.new_id(), **values})

        app.form("ویرایش" if item else "مورد جدید", [kind, title, creator, status, rating, lent, note], ok)

    def fill():
        q = state["q"].lower()
        f = state["filter"]
        rows = [i for i in app.data["items"] if q in f"{i['title']} {i['creator']} {i['note']}".lower()
                and (f == "all" or f in (i["kind"], i["status"]) or (f == "lent" and i["lent_to"]))]
        results.controls = []
        for i in rows[:100]:
            extra = [ft.Text(f"امانت: {i['lent_to']} از {i['lent_date']}", color=AMBER, size=12)] if i["lent_to"] else []
            results.controls.append(box(ft.Row([
                ft.Column([ft.Text(i["title"]), muted(f"{KINDS[i['kind']]}  |  {i['creator']}  |  {STATUS[i['status']]}"),
                           ft.Text("★" * i["rating"], color=AMBER), *extra], expand=True, spacing=0),
                ft.IconButton(ft.Icons.EDIT, on_click=lambda _, i=i: edit(i)), delete_button(app, app.data["items"], i)])))

    def view():
        def search(e):
            state["q"] = e.control.value
            fill()
            page.update()

        def pick(e):
            state["filter"] = e.control.value
            fill()
            page.update()

        async def export(_):
            await app.export("library.csv", csv_bytes([["نوع", "عنوان", "پدیدآور", "وضعیت", "امتیاز", "امانت"],
                             *[[KINDS[i["kind"]], i["title"], i["creator"], STATUS[i["status"]], i["rating"], i["lent_to"]] for i in app.data["items"]]]))

        filters = choice("نمایش", state["filter"], {"all": "همه", **KINDS, **STATUS, "lent": "امانت داده‌شده"})
        filters.on_select = pick
        fill()
        return [heading("کتابخانه", "+ مورد", lambda _: edit()), ft.TextField(label="جستجو", value=state["q"], on_change=search),
                ft.Row([filters, ft.TextButton("خروجی Excel", on_click=export)], wrap=True), results]

    app.start([(ft.Icons.LOCAL_LIBRARY, "مجموعه", view)])


ft.run(main, assets_dir="assets")
