import asyncio
import io

import flet as ft
import segno

import core
from appbase import AMBER, MUTED, App, box, heading, muted
from ui import csv_bytes, delete_button, field


def main(page: ft.Page):
    app = App(page, "nazar", "نظرسنجی رضایت")
    state = {"server": None, "score": 0}
    who, comment = field("نام (اختیاری)"), field("نظر شما (اختیاری)")

    def pick(score):
        def click(_):
            state["score"] = score
            app.render()

        return click

    def submit(_):
        if not state["score"]:
            app.toast("اول ستاره‌ها را انتخاب کنید")
            return
        app.data["ratings"].insert(0, core.rating(state["score"], who.value, comment.value))
        state["score"], who.value, comment.value = 0, "", ""
        app.commit()
        app.toast("سپاس از نظر شما")

    def ask_view():
        stars = ft.Row([ft.IconButton(ft.Icons.STAR if i <= state["score"] else ft.Icons.STAR_BORDER, icon_color=AMBER, icon_size=40,
                                      on_click=pick(i)) for i in range(1, 6)], alignment=ft.MainAxisAlignment.CENTER, rtl=False)
        return [heading("از رسیدگی راضی بودید؟"), box(stars, who, comment, ft.FilledButton("ثبت", on_click=submit))]

    def toggle(_):
        if state["server"]:
            state["server"].stop()
            state["server"] = None
        else:
            try:
                state["server"] = core.Server()
            except OSError as e:
                app.toast(f"شروع نشد: {e}")
        app.render()

    def link_view():
        server = state["server"]
        parts = [muted("همکار باید روی همان شبکه باشد و این برنامه باز بماند. در شبکه‌هایی که ارتباط بین دستگاه‌ها بسته است، از صفحه‌ی «ثبت» استفاده کنید."),
                 ft.FilledButton("توقف" if server else "ساخت QR", on_click=toggle)]
        if server:
            image = io.BytesIO()
            segno.make_qr(server.url).save(image, kind="png", scale=6)
            parts += [ft.Image(src=image.getvalue(), width=220, height=220), ft.Text(server.url, selectable=True, rtl=False)]
        return [heading("نظرسنجی با QR"), box(*parts)]

    def report_view():
        rows = app.data["ratings"]

        async def export(_):
            await app.export("ratings.csv", csv_bytes([["زمان", "امتیاز", "نام", "نظر"], *[[r["time"], r["score"], r["who"], r["comment"]] for r in rows]]))

        bars = [ft.Row([ft.Text(f"{s}★", width=36, rtl=False),
                        ft.ProgressBar(value=sum(r["score"] == s for r in rows) / len(rows) if rows else 0, expand=True, color=AMBER),
                        ft.Text(str(sum(r["score"] == s for r in rows)))]) for s in range(5, 0, -1)]
        return [heading("گزارش", "خروجی Excel", export),
                box(ft.Text(f"میانگین {core.average(rows):.1f} از ۵  ({len(rows)} نظر)", size=20), *bars),
                *[box(ft.Row([ft.Column([ft.Text("★" * r["score"], color=AMBER), ft.Text(r["comment"]),
                                         muted(f"{r['who']} {r['time'].replace('T', ' ')}")], expand=True, spacing=0),
                              delete_button(app, rows, r)])) for r in rows[:100]]]

    async def collect():
        while True:
            await asyncio.sleep(2)
            server = state["server"]
            if server and server.inbox:
                while server.inbox:
                    app.data["ratings"].insert(0, server.inbox.pop(0))
                app.save()
                app.toast("نظر جدید رسید")

    app.start([(ft.Icons.STAR, "ثبت", ask_view), (ft.Icons.QR_CODE, "QR", link_view), (ft.Icons.BAR_CHART, "گزارش", report_view)])
    page.run_task(collect)


ft.run(main, assets_dir="assets")
