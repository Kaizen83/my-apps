from datetime import date

import flet as ft

import core
from appbase import GREEN, MUTED, App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "safar", "سفر موتوری")
    state = {"open": None}

    def edit(trip=None):
        t = trip or {}
        title = ft.TextField(label="نام سفر", value=t.get("title", ""))
        when = ft.TextField(label="تاریخ", value=core.shamsi(t.get("date") or date.today().isoformat()))
        route = ft.TextField(label="مسیر: هر توقف در یک خط", value=t.get("route", ""), multiline=True, min_lines=3, max_lines=8)
        km = ft.TextField(label="کیلومتر کل", value=str(t.get("km", "")))
        per100 = ft.TextField(label="مصرف (لیتر در ۱۰۰ کیلومتر)", value=str(t.get("per100", "")))
        price = ft.TextField(label="قیمت هر لیتر (تومان)", value=str(t.get("price", "")))

        def ok():
            if not title.value.strip():
                raise ValueError("نام سفر را بنویسید")
            try:
                use = float(per100.value.translate(core.records.DIGITS).replace("٫", ".") or 0)
            except ValueError:
                raise ValueError("مصرف را عددی بنویسید")
            values = {"title": title.value.strip(), "date": core.parse_shamsi(when.value), "route": route.value.strip(),
                      "km": core.number(km.value), "per100": max(0.0, use), "price": core.number(price.value)}
            if trip:
                trip.update(values)
            else:
                new = {"id": core.new_id(), "gear": [{"title": g, "done": False} for g in core.GEAR], "expenses": [], **values}
                app.data["trips"].insert(0, new)
                state["open"] = new["id"]

        app.form("ویرایش سفر" if trip else "سفر جدید", [title, when, route, km, per100, price], ok)

    def open_trip(trip_id):
        def click(_):
            state["open"] = trip_id
            app.render()

        return click

    def detail(trip):
        def toggle(item):
            def change(e):
                item["done"] = e.control.value
                app.commit()

            return change

        def add_gear(_):
            name = ft.TextField(label="وسیله")

            def ok():
                if not name.value.strip():
                    raise ValueError("نام را بنویسید")
                trip["gear"].append({"title": name.value.strip(), "done": False})

            app.form("وسیله‌ی جدید", [name], ok)

        def add_expense(_):
            what, amount = ft.TextField(label="شرح (سوخت، غذا…)"), ft.TextField(label="مبلغ (تومان)")

            def ok():
                if not core.number(amount.value):
                    raise ValueError("مبلغ را وارد کنید")
                trip["expenses"].append({"title": what.value.strip() or "هزینه", "amount": core.number(amount.value)})

            app.form("هزینه", [what, amount], ok)

        async def open_map(_):
            url = core.map_url(trip)
            if url:
                await ft.UrlLauncher().launch_url(url)
            else:
                app.toast("حداقل دو توقف بنویسید")

        def delete(_):
            def apply():
                app.data["trips"].remove(trip)
                state["open"] = None
                app.commit()

            app.confirm("سفر حذف شود؟", apply)

        liters = core.fuel_liters(trip)
        summary = [muted(core.shamsi(trip["date"])), ft.Text(f"{trip['km']:,} کیلومتر")]
        if liters:
            summary.append(ft.Text(f"بنزین تقریبی: {liters:.1f} لیتر، {round(liters * trip['price']):,} تومان"))
        summary += [ft.Text(f"هزینه‌ی ثبت‌شده: {core.spent(trip):,} تومان"),
                    ft.Row([ft.FilledButton("مسیر در نقشه", on_click=open_map),
                            ft.OutlinedButton("ویرایش", on_click=lambda _: edit(trip)),
                            ft.TextButton("حذف", on_click=delete)], wrap=True)]
        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=open_trip(None)), heading(trip["title"]),
                box(*summary),
                heading("وسایل", "+ وسیله", add_gear),
                box(*[ft.Checkbox(label=g["title"], value=g["done"], on_change=toggle(g)) for g in trip["gear"]]),
                heading("هزینه‌ها", "+ هزینه", add_expense),
                *[box(ft.Row([ft.Text(e["title"], expand=True), ft.Text(f"{e['amount']:,}")])) for e in trip["expenses"]]]

    def view():
        trip = next((t for t in app.data["trips"] if t["id"] == state["open"]), None)
        if trip:
            return detail(trip)
        out = [heading("سفرها", "+ سفر", lambda _: edit())]
        for t in app.data["trips"]:
            ready = sum(g["done"] for g in t["gear"])
            out.append(box(ft.Text(t["title"], weight=ft.FontWeight.BOLD), muted(f"{core.shamsi(t['date'])}  |  {t['km']:,} کیلومتر"),
                           ft.Text(f"وسایل: {ready} از {len(t['gear'])}", color=GREEN if ready == len(t["gear"]) else MUTED),
                           on_click=open_trip(t["id"])))
        return out

    app.start([(ft.Icons.TWO_WHEELER, "سفرها", view)])


ft.run(main, assets_dir="assets")
