import asyncio
from datetime import date, datetime

import flet as ft

import core
from appbase import AMBER, GREEN, MUTED, App, box, heading, muted

FOCUS = 25 * 60


def main(page: ft.Page):
    app = App(page, "tamarkoz", "تمرکز")
    clock = ft.Text("", size=40, rtl=False)
    hint = ft.Text("", color=MUTED)
    alerted = {"start": None}

    def elapsed():
        if not app.data["running"]:
            return 0
        return int((datetime.now() - datetime.fromisoformat(app.data["running"][0]["start"])).total_seconds())

    def paint():
        seconds = elapsed()
        left = FOCUS - seconds
        clock.value = f"{abs(left) // 60:02d}:{abs(left) % 60:02d}"
        clock.color = GREEN if left > 0 else AMBER
        hint.value = "تا پایان دور تمرکز" if left > 0 else "وقت استراحت است (زمان اضافه)"

    def add_task(_):
        title = ft.TextField(label="نام کار")

        def ok():
            if not title.value.strip():
                raise ValueError("نام را بنویسید")
            app.data["tasks"].append({"id": core.new_id(), "title": title.value.strip()})

        app.form("کار جدید", [title], ok)

    def begin(task_id):
        def click(_):
            core.start(app.data, task_id, datetime.now())
            app.commit()

        return click

    def end(_):
        core.stop(app.data, datetime.now())
        app.commit()

    def timer_view():
        today = date.today()
        out = [heading("تمرکز", "+ کار", add_task)]
        running = app.data["running"][0]["task"] if app.data["running"] else None
        if running:
            paint()
            name = next((t["title"] for t in app.data["tasks"] if t["id"] == running), "")
            out.append(box(ft.Text(name), clock, hint, ft.FilledButton("توقف و ثبت", on_click=end)))
        for t in app.data["tasks"]:
            def delete(_, t=t):
                def apply():
                    if running == t["id"]:
                        core.stop(app.data, datetime.now())
                    app.data["tasks"].remove(t)
                    app.commit()

                app.confirm("کار حذف شود؟ سابقه‌ی زمان می‌ماند.", apply)

            out.append(box(ft.Row([
                ft.Column([ft.Text(t["title"]),
                           muted(f"امروز {core.human(core.total(app.data, t['id'], today))}  |  "
                                 f"این هفته {core.human(core.total(app.data, t['id'], core.week_start(today)))}")],
                          expand=True, spacing=0),
                ft.IconButton(ft.Icons.PLAY_ARROW, disabled=running == t["id"], on_click=begin(t["id"])),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=MUTED, on_click=delete)])))
        return out

    def report_view():
        names = {t["id"]: t["title"] for t in app.data["tasks"]}

        async def export(_):
            await app.export(f"tamarkoz-{date.today()}.csv", core.report(app.data))

        out = [heading("سابقه", "خروجی Excel", export)]
        for s in app.data["sessions"][:100]:
            def delete(_, s=s):
                def apply():
                    app.data["sessions"].remove(s)
                    app.commit()

                app.confirm("حذف شود؟", apply)

            out.append(box(ft.Row([
                ft.Column([ft.Text(names.get(s["task"], "حذف‌شده")), muted(s["start"].replace("T", "  "))], expand=True, spacing=0),
                ft.Text(core.human(s["seconds"])), ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=MUTED, on_click=delete)])))
        return out

    async def tick():
        while True:
            await asyncio.sleep(1)
            if app.data["running"] and page.navigation_bar.selected_index == 0:
                paint()
                start = app.data["running"][0]["start"]
                if elapsed() >= FOCUS and alerted["start"] != start:
                    alerted["start"] = start
                    app.toast("۲۵ دقیقه تمام شد؛ استراحت کنید")
                page.update()

    app.start([(ft.Icons.TIMER, "تایمر", timer_view), (ft.Icons.BAR_CHART, "سابقه", report_view)])
    page.run_task(tick)


ft.run(main, assets_dir="assets")
