from datetime import date

import flet as ft
import jdatetime

import core
from appbase import AMBER, GREEN, MUTED, App, box, heading, muted

MONTHS = ("فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند")


def main(page: ft.Page):
    app = App(page, "monasebat", "مناسبت‌ها")

    def edit(event=None):
        e = event or {}
        now = jdatetime.date.today()
        title = ft.TextField(label="مناسبت (تولد، سالگرد…)", value=e.get("title", ""))
        day = ft.TextField(label="روز", value=str(e.get("day", now.day)))
        month = ft.Dropdown(label="ماه", value=str(e.get("month", now.month)), options=[
            ft.DropdownOption(key=str(i), text=m) for i, m in enumerate(MONTHS, 1)])
        year = ft.TextField(label="سال شروع (اختیاری، مثل 1370)", value=str(e.get("year") or ""))

        def ok():
            m, d, y = int(month.value), core.number(day.value), core.number(year.value)
            if not title.value.strip():
                raise ValueError("نام مناسبت را بنویسید")
            if not 1 <= d <= (31 if m <= 6 else 30):
                raise ValueError("روز درست نیست")
            if y and not 1200 <= y <= 1500:
                raise ValueError("سال درست نیست")
            values = {"title": title.value.strip(), "month": m, "day": d, "year": y or None}
            if event:
                event.update(values)
            else:
                app.data["events"].append({"id": core.new_id(), **values})

        app.form("ویرایش" if event else "مناسبت جدید", [title, day, month, year], ok)

    def view():
        today = date.today()

        async def export(_):
            await app.export("monasebat.ics", core.ics_bytes(app.data["events"], today))

        out = [heading("مناسبت‌ها", "+ مناسبت", lambda _: edit()),
               ft.TextButton("افزودن به تقویم Outlook (۵ سال)", on_click=export, disabled=not app.data["events"])]
        for event in sorted(app.data["events"], key=lambda e: core.next_date(e, today)):
            when = core.next_date(event, today)
            left = (when - today).days
            age = core.years(event, when)

            def delete(_, event=event):
                def apply():
                    app.data["events"].remove(event)
                    app.commit()

                app.confirm("حذف شود؟", apply)

            out.append(box(ft.Row([
                ft.Column([ft.Text("امروز" if not left else str(left), size=26, color=AMBER if left <= 7 else GREEN),
                           muted("روز" if left else "")], spacing=0, width=70),
                ft.Column([ft.Text(event["title"]),
                           muted(f"{event['day']} {MONTHS[event['month'] - 1]}" + (f"  |  {age} ساله" if age and age > 0 else ""))],
                          expand=True, spacing=0),
                ft.IconButton(ft.Icons.EDIT, on_click=lambda _, event=event: edit(event)),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=MUTED, on_click=delete)])))
        return out

    app.start([(ft.Icons.CAKE, "مناسبت‌ها", view)])


ft.run(main, assets_dir="assets")
