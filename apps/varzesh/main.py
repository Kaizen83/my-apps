import asyncio
from datetime import date

import flet as ft

import core
from appbase import AMBER, GREEN, App, box, heading, muted
from ui import area, delete_button, field, need


def main(page: ft.Page):
    app = App(page, "varzesh", "مربی ورزش")
    state = {"plan": None, "done": [], "rest": None}
    clock = ft.Text("", size=40, color=AMBER, rtl=False)

    def edit(plan=None):
        name = field("نام برنامه", (plan or {}).get("name"))
        lines = area("هر خط: حرکت | ست | تکرار | وزنه | استراحت(ثانیه)", core.format_exercises(plan["exercises"]) if plan else "", 6)

        def ok():
            values = {"name": need(name.value.strip(), "نام را بنویسید"), "exercises": core.parse_exercises(lines.value)}
            if plan:
                plan.update(values)
            else:
                app.data["plans"].append({"id": core.new_id(), **values})

        app.form("برنامه‌ی تمرین", [name, lines], ok)

    def begin(plan):
        def click(_):
            state.update(plan=plan, done=[0] * len(plan["exercises"]), rest=None)
            app.render()

        return click

    async def countdown(end):
        loop = asyncio.get_running_loop()
        while state["rest"] == end:
            left = max(0, round(end - loop.time()))
            clock.value = f"استراحت {left}" if left else "ست بعد!"
            page.update()
            if not left:
                app.toast("استراحت تمام شد")
                return
            await asyncio.sleep(0.5)

    def set_done(i, exercise):
        async def click(_):
            state["done"][i] += 1
            state["rest"] = asyncio.get_running_loop().time() + exercise["rest"]
            clock.value = f"استراحت {exercise['rest']}"
            app.render()
            page.run_task(countdown, state["rest"])

        return click

    def finish(_):
        plan = state["plan"]
        sets, reps, volume = core.totals(plan, state["done"])
        if sets:
            app.data["sessions"].insert(0, {"id": core.new_id(), "plan": plan["name"], "date": date.today().isoformat(),
                                            "sets": sets, "reps": reps, "volume": volume})
            app.save()
        state.update(plan=None, rest=None)
        clock.value = ""
        app.render()

    def train_view():
        plan = state["plan"]
        if plan:
            out = [heading(plan["name"]), clock]
            for i, e in enumerate(plan["exercises"]):
                done = state["done"][i]
                out.append(box(ft.Text(e["name"], size=17),
                               muted(f"{e['sets']} ست × {e['reps']}" + (f"  |  {e['weight']} کیلو" if e["weight"] else "")),
                               ft.ProgressBar(value=done / e["sets"], color=GREEN),
                               ft.FilledButton(f"ست {min(done + 1, e['sets'])} انجام شد", on_click=set_done(i, e), disabled=done >= e["sets"])))
            return out + [ft.OutlinedButton("پایان تمرین", on_click=finish)]
        return [heading("برنامه‌ها", "+ برنامه", lambda _: edit()),
                *[box(ft.Row([ft.Text(p["name"], expand=True), delete_button(app, app.data["plans"], p)]),
                      muted("، ".join(e["name"] for e in p["exercises"])),
                      ft.Row([ft.FilledButton("شروع", on_click=begin(p)), ft.OutlinedButton("ویرایش", on_click=lambda _, p=p: edit(p))]))
                  for p in app.data["plans"]]]

    def progress_view():
        rows = app.data["sessions"]
        top = max((s["reps"] for s in rows[:20]), default=1) or 1
        return [heading("پیشرفت"), muted("طول نوار: جمع تکرارهای هر جلسه"),
                *[box(ft.Row([ft.Column([ft.Text(f"{s['plan']}  |  {core.shamsi(s['date'])}"),
                                         ft.ProgressBar(value=min(1, s["reps"] / top), color=GREEN),
                                         muted(f"{s['sets']} ست، {s['reps']} تکرار، {s['volume']:,} کیلو جابه‌جایی")], expand=True),
                              delete_button(app, rows, s)])) for s in rows[:60]]]

    app.start([(ft.Icons.FITNESS_CENTER, "تمرین", train_view), (ft.Icons.TRENDING_UP, "پیشرفت", progress_view)])


ft.run(main, assets_dir="assets")
