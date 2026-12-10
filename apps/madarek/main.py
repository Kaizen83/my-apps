import flet as ft

import core
import files
from appbase import AMBER, GREEN, RED, App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "madarek", "بایگانی مدارک")
    state = {"q": "", "open": None}
    results = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def status(doc):
        left = core.days_left(doc)
        if left is None:
            return muted("بدون تاریخ انقضا")
        note = "منقضی شده" if left < 0 else "امروز منقضی می‌شود" if left == 0 else f"{left} روز مانده"
        return ft.Text(f"{core.shamsi(doc['expiry'])} ({note})", color=RED if left <= 0 else AMBER if left <= 30 else GREEN)

    def edit(doc=None):
        d = doc or {}
        title = ft.TextField(label="عنوان (گارانتی، بیمه، فاکتور…)", value=d.get("title", ""))
        expiry = ft.TextField(label="تاریخ انقضا (اختیاری)", value=core.shamsi(d["expiry"]) if d.get("expiry") else "")
        note = ft.TextField(label="توضیح", value=d.get("note", ""), multiline=True, max_lines=5)

        def ok():
            if not title.value.strip():
                raise ValueError("عنوان را بنویسید")
            values = {"title": title.value.strip(), "note": note.value.strip(),
                      "expiry": core.parse_shamsi(expiry.value) if expiry.value.strip() else None}
            if doc:
                doc.update(values)
            else:
                new = {"id": core.new_id(), "files": [], **values}
                app.data["docs"].append(new)
                state["open"] = new["id"]

        app.form("ویرایش" if doc else "مدرک جدید", [title, expiry, note], ok)

    def open_doc(doc_id):
        def click(_):
            state["open"] = doc_id
            app.render()

        return click

    def detail(doc):
        def delete(_):
            def apply():
                files.remove(app, doc)
                app.data["docs"].remove(doc)
                state["open"] = None
                app.commit()

            app.confirm("مدرک و فایل‌هایش حذف شود؟", apply)

        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=open_doc(None)), heading(doc["title"]),
                box(status(doc), ft.Text(doc.get("note", ""), selectable=True)), files.strip(app, doc),
                ft.Row([ft.OutlinedButton("ویرایش", on_click=lambda _: edit(doc)), ft.TextButton("حذف", on_click=delete)])]

    def fill():
        q = state["q"].lower()
        found = [d for d in app.data["docs"] if q in f"{d['title']} {d.get('note', '')}".lower()]
        found.sort(key=lambda d: d.get("expiry") or "9999")
        results.controls = [box(ft.Text(d["title"]), status(d), on_click=open_doc(d["id"])) for d in found]

    def view():
        doc = next((d for d in app.data["docs"] if d["id"] == state["open"]), None)
        if doc:
            return detail(doc)

        def search(e):
            state["q"] = e.control.value
            fill()
            page.update()

        fill()
        return [heading("مدارک", "+ مدرک", lambda _: edit()),
                muted("فایل‌ها رمزنگاری نمی‌شوند. همگام‌سازی فقط نوشته‌ها را می‌برد؛ برای عکس‌ها از پشتیبان zip استفاده کنید."),
                ft.TextField(label="جستجو", value=state["q"], on_change=search), results]

    app.start([(ft.Icons.FOLDER_SHARED, "مدارک", view)])


ft.run(main, assets_dir="assets")
