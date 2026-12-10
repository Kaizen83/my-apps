from datetime import date

import flet as ft

import core
from appbase import AMBER, GREEN, MUTED, RED, App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "khaneyar", "خانه‌یار")

    def delete(key, item):
        def apply():
            app.data[key].remove(item)
            app.commit()

        return ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=MUTED, on_click=lambda _: app.confirm("حذف شود؟", apply))

    def need(value, message):
        if not value:
            raise ValueError(message)
        return value

    def edit_item(item=None):
        title = ft.TextField(label="کار یا قبض", value=item["title"] if item else "")
        every = ft.TextField(label="هر چند روز", value=str(item["every"] if item else 30))
        due = ft.TextField(label="موعد بعدی (مثل 1405/10/01)",
                           value=core.shamsi(item["due"]) if item and item["due"] else "")

        def ok():
            name = need(title.value.strip(), "نام را بنویسید")
            days = core.number(every.value)
            if not 0 < days <= 3650:
                raise ValueError("بازه بین 1 تا 3650 روز")
            try:
                when = core.parse_shamsi(due.value) if due.value.strip() else None
            except (ValueError, TypeError):
                raise ValueError("تاریخ درست نیست")
            if item:
                item.update(title=name, every=days, due=when)
            else:
                app.data["items"].append({"id": core.new_id(), "title": name, "every": days, "due": when})

        app.form("ویرایش" if item else "مورد جدید", [title, every, due], ok)

    def mark_done(item):
        amount = ft.TextField(label="هزینه (تومان، اختیاری)")
        app.form(f"انجام شد: {item['title']}", [amount],
                 lambda: core.done(app.data, item, core.number(amount.value), date.today()))

    def jobs_view():
        out = [heading("کارها و قبض‌ها", "+ مورد", lambda _: edit_item())]
        for item in sorted(app.data["items"], key=lambda i: i["due"] or "9999"):
            if item["due"]:
                left = (date.fromisoformat(item["due"]) - date.today()).days
                note = f"{-left} روز گذشته" if left < 0 else "امروز" if left == 0 else f"{left} روز دیگر"
                status = ft.Text(f"{core.shamsi(item['due'])} ({note})", color=RED if left <= 0 else AMBER if left <= 7 else GREEN)
            else:
                status = muted("موعد تعیین نشده")
            buttons = [ft.FilledButton("انجام شد", on_click=lambda _, i=item: mark_done(i)),
                       ft.OutlinedButton("ویرایش", on_click=lambda _, i=item: edit_item(i))]
            if item["due"]:
                async def remind(_, i=item):
                    await app.export("reminder.ics", core.ics_bytes(i))

                buttons.append(ft.TextButton("یادآور تقویم", on_click=remind))
            out.append(box(ft.Row([ft.Text(item["title"], expand=True, weight=ft.FontWeight.BOLD), delete("items", item)]),
                           status, ft.Row(buttons, wrap=True)))
        return out

    def costs_view():
        out = [heading("هزینه‌ها"), box(muted("جمع امسال"), ft.Text(f"{core.year_total(app.data, date.today()):,} تومان", size=24))]
        for c in app.data["costs"][:100]:
            out.append(box(ft.Row([ft.Column([ft.Text(c["title"]), muted(core.shamsi(c["date"]))], expand=True, spacing=0),
                                   ft.Text(f"{c['amount']:,}"), delete("costs", c)])))
        return out

    def add_contact(_):
        name, job, phone = ft.TextField(label="نام"), ft.TextField(label="تخصص"), ft.TextField(label="تلفن")
        app.form("تعمیرکار جدید", [name, job, phone], lambda: app.data["contacts"].append(
            {"id": core.new_id(), "name": need(name.value.strip(), "نام را بنویسید"),
             "job": job.value.strip(), "phone": need(phone.value.strip(), "تلفن را بنویسید")}))

    def contacts_view():
        out = [heading("تعمیرکارها", "+ نفر", add_contact)]
        for c in app.data["contacts"]:
            async def copy(_, number=c["phone"]):
                await ft.Clipboard().set(number)
                app.toast("شماره کپی شد")

            out.append(box(ft.Row([ft.Column([ft.Text(c["name"]), muted(f"{c['job']}  |  {c['phone']}")], expand=True, spacing=0),
                                   ft.IconButton(ft.Icons.COPY, on_click=copy), delete("contacts", c)])))
        return out

    app.start([(ft.Icons.HOME_REPAIR_SERVICE, "کارها", jobs_view), (ft.Icons.PAYMENTS, "هزینه‌ها", costs_view),
               (ft.Icons.CONTACTS, "تعمیرکار", contacts_view)])


ft.run(main, assets_dir="assets")
