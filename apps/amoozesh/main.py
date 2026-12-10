import random
from datetime import date

import flet as ft

import core
from appbase import GREEN, App, box, heading, muted
from ui import area, csv_bytes, delete_button, field, need


def main(page: ft.Page):
    app = App(page, "amoozesh", "آموزش Outlook")
    state = {"open": None, "quiz": None}
    name = field("نام شرکت‌کننده")

    def go(lesson_id):
        def click(_):
            state.update(open=lesson_id, quiz=None)
            app.render()

        return click

    def edit(lesson=None):
        v = lesson or {}
        title, body = field("عنوان درس", v.get("title")), area("متن درس", v.get("body"))

        def ok():
            values = {"title": need(title.value.strip(), "عنوان را بنویسید"), "body": need(body.value.strip(), "متن را بنویسید")}
            if lesson:
                lesson.update(values)
            else:
                app.data["lessons"].append({"id": core.new_id(), "questions": [], **values})

        app.form("ویرایش درس" if lesson else "درس جدید", [title, body], ok)

    def add_question(lesson):
        fields = [field(x) for x in ("سؤال", "پاسخ درست", "گزینه‌ی غلط ۱", "گزینه‌ی غلط ۲", "گزینه‌ی غلط ۳")]

        def ok():
            values = [f.value.strip() for f in fields]
            if not all(values) or len(set(values[1:])) < 4:
                raise ValueError("همه را پر کنید و گزینه‌ها متفاوت باشند")
            lesson["questions"].append({"q": values[0], "options": values[1:]})

        app.form("سؤال جدید", fields, ok)

    def begin(lesson):
        def click(_):
            if not name.value.strip():
                app.toast("نام را بنویسید")
                return
            order = random.sample(lesson["questions"], len(lesson["questions"]))
            state["quiz"] = {"order": order, "i": 0, "score": 0, "options": random.sample(order[0]["options"], 4)}
            app.render()

        return click

    def answer(lesson, option):
        def click(_):
            q = state["quiz"]
            right = q["order"][q["i"]]["options"][0]
            q["score"] += option == right
            app.toast("درست ✓" if option == right else f"پاسخ درست: {right}")
            q["i"] += 1
            if q["i"] == len(q["order"]):
                app.data["results"].insert(0, {"id": core.new_id(), "name": name.value.strip(), "lesson": lesson["title"],
                                               "score": q["score"], "total": q["i"], "date": date.today().isoformat()})
                name.value = ""
                state["quiz"] = None
                app.save()
                app.toast(f"امتیاز: {q['score']} از {q['i']}")
            else:
                q["options"] = random.sample(q["order"][q["i"]]["options"], 4)
            app.render()

        return click

    def lessons_view():
        lesson = next((x for x in app.data["lessons"] if x["id"] == state["open"]), None)
        if not lesson:
            async def export(_):
                await app.export("outlook-training.html", core.handout(app.data["lessons"]))

            return [heading("درس‌ها", "+ درس", lambda _: edit()), ft.TextButton("جزوه‌ی چاپی همه‌ی درس‌ها", on_click=export),
                    *[box(ft.Text(x["title"]), muted(f"{len(x['questions'])} سؤال"), on_click=go(x["id"])) for x in app.data["lessons"]]]
        q = state["quiz"]
        if q:
            return [ft.TextButton("انصراف", on_click=go(lesson["id"])), muted(f"سؤال {q['i'] + 1} از {len(q['order'])}"),
                    box(ft.Text(q["order"][q["i"]]["q"], size=19)),
                    *[ft.OutlinedButton(o, on_click=answer(lesson, o), height=48) for o in q["options"]]]

        def remove(_):
            def apply():
                app.data["lessons"].remove(lesson)
                state["open"] = None
                app.commit()

            app.confirm("درس حذف شود؟", apply)

        out = [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go(None)), heading(lesson["title"]),
               box(ft.Text(lesson["body"], selectable=True))]
        if lesson["questions"]:
            out.append(box(name, ft.FilledButton("شروع آزمون", on_click=begin(lesson))))
        out.append(ft.Row([ft.OutlinedButton("+ سؤال", on_click=lambda _: add_question(lesson)),
                           ft.TextButton("ویرایش", on_click=lambda _: edit(lesson)), ft.TextButton("حذف", on_click=remove)], wrap=True))
        return out

    def results_view():
        rows = app.data["results"]

        async def export(_):
            await app.export("results.csv", csv_bytes([["تاریخ", "نام", "درس", "امتیاز", "از"],
                                                      *[[core.shamsi(r["date"]), r["name"], r["lesson"], r["score"], r["total"]] for r in rows]]))

        return [heading("نتایج", "خروجی Excel", export),
                *[box(ft.Row([ft.Column([ft.Text(r["name"]), muted(f"{r['lesson']}  |  {core.shamsi(r['date'])}")], expand=True, spacing=0),
                              ft.Text(f"{r['score']} / {r['total']}", color=GREEN, rtl=False), delete_button(app, rows, r)])) for r in rows[:100]]]

    app.start([(ft.Icons.SCHOOL, "درس‌ها", lessons_view), (ft.Icons.LEADERBOARD, "نتایج", results_view)])


ft.run(main, assets_dir="assets")
