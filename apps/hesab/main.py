from datetime import date

import flet as ft
import jdatetime

import core
from appbase import GREEN, MUTED, RED, App, box, heading, muted


def shamsi(iso):
    return jdatetime.date.fromgregorian(date=date.fromisoformat(iso)).strftime("%Y/%m/%d")


def main(page: ft.Page):
    app = App(page, "hesab", "حساب‌یار")
    state = {"person": None}

    def describe(amount):
        if amount > 0:
            return f"به من بدهکار است: {amount:,} تومان", GREEN
        if amount < 0:
            return f"من بدهکارم: {-amount:,} تومان", RED
        return "تسویه", MUTED

    def add_person(_):
        name = ft.TextField(label="نام")

        def ok():
            if not name.value.strip():
                raise ValueError("نام را بنویسید")
            app.data["people"].append({"id": core.new_id(), "name": name.value.strip()})

        app.form("شخص جدید", [name], ok)

    def add_entry(person):
        kind = ft.Dropdown(label="چه شد؟", value="1", options=[
            ft.DropdownOption(key="1", text="من دادم (طلبم زیاد شد)"),
            ft.DropdownOption(key="-1", text="من گرفتم (بدهی‌ام زیاد شد)")])
        amount = ft.TextField(label="مبلغ (تومان)", keyboard_type=ft.KeyboardType.NUMBER)
        note = ft.TextField(label="شرح")

        def ok():
            value = core.number(amount.value)
            if not value:
                raise ValueError("مبلغ را وارد کنید")
            app.data["entries"].insert(0, {"id": core.new_id(), "person": person["id"], "amount": value * int(kind.value),
                                           "note": note.value.strip(), "date": date.today().isoformat()})

        app.form(person["name"], [kind, amount, note], ok)

    def detail(person):
        def back(_):
            state["person"] = None
            app.render()

        def settle():
            rest = core.balance(app.data, person["id"])
            app.data["entries"].insert(0, {"id": core.new_id(), "person": person["id"], "amount": -rest,
                                           "note": "تسویه", "date": date.today().isoformat()})
            app.commit()

        def remove():
            app.data["people"].remove(person)
            app.data["entries"] = [e for e in app.data["entries"] if e["person"] != person["id"]]
            state["person"] = None
            app.commit()

        total = core.balance(app.data, person["id"])
        text, color = describe(total)
        buttons = [ft.FilledButton("+ ثبت", on_click=lambda _: add_entry(person))]
        if total:
            buttons.append(ft.OutlinedButton("تسویه کامل", on_click=lambda _: app.confirm("تسویه ثبت شود؟", settle)))
        buttons.append(ft.TextButton("حذف شخص", on_click=lambda _: app.confirm("شخص و همه‌ی سابقه حذف شود؟", remove)))
        out = [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=back), heading(person["name"]),
               box(ft.Text(text, color=color, size=18), ft.Row(buttons, wrap=True))]
        for entry in [e for e in app.data["entries"] if e["person"] == person["id"]]:
            def delete(_, e=entry):
                def apply():
                    app.data["entries"].remove(e)
                    app.commit()

                app.confirm("حذف شود؟", apply)

            out.append(box(ft.Row([
                ft.Column([ft.Text(entry["note"] or "—"), muted(shamsi(entry["date"]))], expand=True, spacing=0),
                ft.Text(f"{entry['amount']:+,}", color=GREEN if entry["amount"] > 0 else RED, rtl=False),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=MUTED, on_click=delete)])))
        return out

    def view():
        person = next((p for p in app.data["people"] if p["id"] == state["person"]), None)
        if person:
            return detail(person)
        balances = {p["id"]: core.balance(app.data, p["id"]) for p in app.data["people"]}

        async def export(_):
            await app.export(f"hesab-{date.today()}.csv", core.report(app.data))

        out = [heading("طلب و بدهی", "+ شخص", add_person),
               box(ft.Text(f"طلب من: {sum(v for v in balances.values() if v > 0):,} تومان", color=GREEN),
                   ft.Text(f"بدهی من: {-sum(v for v in balances.values() if v < 0):,} تومان", color=RED),
                   ft.TextButton("خروجی Excel (CSV)", on_click=export))]
        for p in sorted(app.data["people"], key=lambda p: -abs(balances[p["id"]])):
            text, color = describe(balances[p["id"]])

            def open_person(_, pid=p["id"]):
                state["person"] = pid
                app.render()

            out.append(box(ft.Text(p["name"], weight=ft.FontWeight.BOLD), ft.Text(text, color=color), on_click=open_person))
        return out

    app.start([(ft.Icons.PEOPLE, "اشخاص", view)])


ft.run(main, assets_dir="assets")
