import flet as ft

import core
from appbase import GREEN, RED, App, box, heading, muted
from ui import area, delete_button, field, need


def main(page: ft.Page):
    app = App(page, "dong", "دنگ و قرعه")
    state = {"open": None}
    names = area("نام‌ها، هر خط یک نفر", "", 5)
    count = field("چند برنده", "1")
    winners = ft.Column()

    def go(group_id):
        def click(_):
            state["open"] = group_id
            app.render()

        return click

    def new_group(_):
        title, members = field("عنوان (سفر، شام…)"), area("اعضا، هر خط یک نفر")

        def ok():
            people = list(dict.fromkeys(x.strip() for x in members.value.splitlines() if x.strip()))
            if len(people) < 2:
                raise ValueError("حداقل دو نفر")
            group = {"id": core.new_id(), "title": need(title.value.strip(), "عنوان را بنویسید"), "members": people, "expenses": []}
            app.data["groups"].insert(0, group)
            state["open"] = group["id"]

        app.form("دورهمی جدید", [title, members], ok)

    def add_expense(group):
        who = ft.Dropdown(label="چه کسی پرداخت کرد", value=group["members"][0],
                          options=[ft.DropdownOption(key=m, text=m) for m in group["members"]])
        what, amount = field("بابت"), field("مبلغ (تومان)")
        boxes = [ft.Checkbox(label=m, value=True) for m in group["members"]]

        def ok():
            people = [b.label for b in boxes if b.value]
            if not core.number(amount.value) or not people:
                raise ValueError("مبلغ و حداقل یک نفر")
            group["expenses"].append({"who": who.value, "what": what.value.strip() or "هزینه", "amount": core.number(amount.value), "for": people})

        app.form("هزینه", [who, what, amount, muted("سهم چه کسانی؟"), *boxes], ok)

    def detail(group):
        pay = core.transfers(group)
        summary = "\n".join(f"{a} ← بدهد به {b}: {n:,} تومان" for a, b, n in pay) or "حساب صاف است ✓"

        async def copy(_):
            await ft.Clipboard().set(f"{group['title']}\n{summary}")
            app.toast("کپی شد")

        def remove(_):
            def apply():
                app.data["groups"].remove(group)
                state["open"] = None
                app.commit()

            app.confirm("حذف شود؟", apply)

        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go(None)), heading(group["title"], "+ هزینه", lambda _: add_expense(group)),
                box(*[ft.Text(f"{m}: {v:+,}", color=GREEN if v >= 0 else RED) for m, v in core.balances(group).items()]),
                box(ft.Text("تسویه", weight=ft.FontWeight.BOLD), ft.Text(summary, selectable=True), ft.TextButton("کپی برای گروه", on_click=copy)),
                *[box(ft.Row([ft.Column([ft.Text(f"{e['what']}: {e['amount']:,}"), muted(f"{e['who']} پرداخت کرد، سهم {len(e['for'])} نفر")],
                                        expand=True, spacing=0), delete_button(app, group["expenses"], e)])) for e in group["expenses"]],
                ft.TextButton("حذف دورهمی", on_click=remove)]

    def split_view():
        group = next((g for g in app.data["groups"] if g["id"] == state["open"]), None)
        if group:
            return detail(group)
        return [heading("دنگ‌حساب", "+ دورهمی", new_group),
                *[box(ft.Text(g["title"]), muted("، ".join(g["members"])), on_click=go(g["id"])) for g in app.data["groups"]]]

    def draw(_):
        people = [x.strip() for x in names.value.splitlines() if x.strip()]
        if len(people) < 2:
            app.toast("حداقل دو نام")
            return
        winners.controls = [ft.Text(f"🎉 {w}", size=28, color=GREEN) for w in core.draw(people, core.number(count.value))]
        page.update()

    def lottery_view():
        return [heading("قرعه‌کشی"), names, count, ft.FilledButton("قرعه بکش", on_click=draw, height=52), winners]

    app.start([(ft.Icons.RECEIPT_LONG, "دنگ", split_view), (ft.Icons.CASINO, "قرعه", lottery_view)])


ft.run(main, assets_dir="assets")
