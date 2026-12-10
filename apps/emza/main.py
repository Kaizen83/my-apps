import flet as ft

import core
from appbase import App, box, heading, muted

COLORS = {"#1f4e79": "سرمه‌ای", "#0f6e56": "سبز", "#8b1e2d": "زرشکی", "#333333": "ذغالی"}


def main(page: ft.Page):
    app = App(page, "emza", "امضاساز Outlook")
    style = {"color": "#1f4e79", "rtl": False}

    def edit(person=None):
        inputs = {k: ft.TextField(label=label, value=(person or {}).get(k, "")) for k, label in core.FIELDS}

        def ok():
            values = {k: f.value.strip() for k, f in inputs.items()}
            if not values["name"]:
                raise ValueError("نام را بنویسید")
            if person:
                person.update(values)
            else:
                app.data["people"].append({"id": core.new_id(), **values})

        app.form("ویرایش" if person else "امضای جدید", list(inputs.values()), ok)

    def card(person):
        async def save(_):
            await app.export("signature.htm", core.html(person, style["color"], style["rtl"]).encode("utf-8"))

        def delete(_):
            def apply():
                app.data["people"].remove(person)
                app.commit()

            app.confirm("حذف شود؟", apply)

        preview = ft.Column([ft.Text(person["name"], weight=ft.FontWeight.BOLD, color=style["color"], size=16),
                             *[ft.Text(person[k], color="#333333", size=12) for k, _ in core.FIELDS[1:] if person.get(k)]],
                            spacing=1, rtl=style["rtl"])
        return box(ft.Container(preview, bgcolor="#ffffff", padding=12, border_radius=8),
                   ft.Row([ft.FilledButton("ذخیره‌ی امضا", on_click=save), ft.OutlinedButton("ویرایش", on_click=lambda _: edit(person)),
                           ft.TextButton("حذف", on_click=delete)], wrap=True))

    def view():
        def color(e):
            style["color"] = e.control.value
            app.render()

        def direction(e):
            style["rtl"] = e.control.value
            app.render()

        async def import_people(_):
            try:
                picked = await app.pick(["csv"])
                if not picked:
                    return
                people = core.from_csv(picked[1])
            except Exception:
                app.toast("فایل خوانده نشد؛ CSV UTF-8 ذخیره کنید")
                return
            app.data["people"] += people
            app.commit()
            app.toast(f"{len(people)} نفر اضافه شد")

        async def export_all(_):
            await app.export("signatures.zip", core.all_zip(app.data["people"], style["color"], style["rtl"]))

        return [heading("امضاساز", "+ امضا", lambda _: edit()),
                muted("فایل htm را در مرورگر باز کنید، Ctrl+A و Ctrl+C بزنید و در Outlook ← Settings ← Signatures بچسبانید."),
                ft.Row([ft.Dropdown(value=style["color"], on_select=color, options=[
                    ft.DropdownOption(key=k, text=v) for k, v in COLORS.items()]),
                    ft.Switch(label="راست‌به‌چپ", value=style["rtl"], on_change=direction)], wrap=True),
                ft.Row([ft.TextButton("ورود گروهی (CSV)", on_click=import_people),
                        ft.TextButton("خروجی همه (zip)", on_click=export_all)], wrap=True),
                muted("ستون‌های CSV: name,title,department,company,phone,mobile,email,website"),
                *[card(p) for p in app.data["people"]]]

    app.start([(ft.Icons.DRAW, "امضاها", view)])


ft.run(main, assets_dir="assets")
