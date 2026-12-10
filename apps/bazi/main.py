import asyncio
import random

import flet as ft

import core
from appbase import AMBER, GREEN, RED, App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "bazi", "دورهمی")
    quiz = {"order": [], "i": 0, "score": 0, "options": [], "chosen": None}
    mime = {"scores": [0, 0], "team": 0, "word": None, "end": None, "used": set()}
    clock = ft.Text("60", size=48, rtl=False)

    # ---------- quiz ----------
    def shuffle_options():
        if quiz["i"] < len(quiz["order"]):
            options = quiz["order"][quiz["i"]]["options"]
            quiz["options"] = random.sample(options, len(options))
        quiz["chosen"] = None

    def new_quiz(_):
        questions = app.data["questions"]
        quiz.update(order=random.sample(questions, min(10, len(questions))), i=0, score=0)
        shuffle_options()
        app.render()

    def answer(option):
        def click(_):
            if quiz["chosen"] is None:
                quiz["chosen"] = option
                quiz["score"] += option == quiz["order"][quiz["i"]]["options"][0]
                app.render()

        return click

    def following(_):
        quiz["i"] += 1
        shuffle_options()
        app.render()

    def add_question(_):
        fields = [ft.TextField(label=x) for x in ("سؤال", "پاسخ درست", "گزینه‌ی غلط ۱", "گزینه‌ی غلط ۲", "گزینه‌ی غلط ۳")]

        def ok():
            values = [f.value.strip() for f in fields]
            if not all(values) or len(set(values[1:])) < 4:
                raise ValueError("همه را پر کنید و گزینه‌ها متفاوت باشند")
            app.data["questions"].append({"id": core.new_id(), "q": values[0], "options": values[1:]})

        app.form("سؤال جدید", fields, ok)

    def quiz_view():
        out = [heading("مسابقه", "+ سؤال", add_question)]
        if quiz["i"] >= len(quiz["order"]):
            if quiz["order"]:
                out.append(box(ft.Text(f"امتیاز: {quiz['score']} از {len(quiz['order'])}", size=24, color=GREEN)))
            return out + [ft.FilledButton("شروع دور ۱۰ سؤالی", on_click=new_quiz, height=52)]
        question = quiz["order"][quiz["i"]]
        out += [muted(f"سؤال {quiz['i'] + 1} از {len(quiz['order'])}"), box(ft.Text(question["q"], size=20))]
        for option in quiz["options"]:
            color = None
            if quiz["chosen"] is not None:
                color = GREEN if option == question["options"][0] else RED if option == quiz["chosen"] else None
            out.append(ft.OutlinedButton(option, on_click=answer(option), height=48,
                                         style=ft.ButtonStyle(bgcolor=color, color="#000000" if color else None)))
        if quiz["chosen"] is not None:
            out.append(ft.FilledButton("بعدی", on_click=following))
        return out

    # ---------- pantomime ----------
    def next_word():
        words = [w["w"] for w in app.data["words"]]
        left = [w for w in words if w not in mime["used"]]
        if not left:
            mime["used"].clear()
            left = words
        mime["word"] = random.choice(left) if left else None
        mime["used"].add(mime["word"])

    async def countdown(end):
        loop = asyncio.get_running_loop()
        while mime["end"] == end:
            left = max(0, round(end - loop.time()))
            clock.value = str(left)
            clock.color = RED if left <= 10 else AMBER
            if not left:
                mime.update(end=None, word=None, team=1 - mime["team"])
                app.toast("وقت تمام شد")
                if page.navigation_bar.selected_index == 1:
                    app.render()
                return
            page.update()
            await asyncio.sleep(0.5)

    async def begin(_):
        next_word()
        mime["end"] = asyncio.get_running_loop().time() + 60
        clock.value = "60"
        app.render()
        page.run_task(countdown, mime["end"])

    def result(point):
        def click(_):
            mime["scores"][mime["team"]] += point
            next_word()
            app.render()

        return click

    def add_word(_):
        field = ft.TextField(label="کلمه یا عبارت")

        def ok():
            if not field.value.strip():
                raise ValueError("بنویسید")
            app.data["words"].append({"id": core.new_id(), "w": field.value.strip()})

        app.form("کلمه‌ی جدید", [field], ok)

    def reset(_):
        mime.update(scores=[0, 0], team=0, end=None, word=None)
        app.render()

    def mime_view():
        out = [heading("پانتومیم", "+ کلمه", add_word),
               box(ft.Text(f"گروه ۱: {mime['scores'][0]}   |   گروه ۲: {mime['scores'][1]}", size=20),
                   muted(f"نوبت گروه {mime['team'] + 1}"), ft.TextButton("صفر کردن امتیازها", on_click=reset))]
        if mime["end"] is None:
            return out + [muted("فقط بازیگر صفحه را ببیند."), ft.FilledButton("شروع نوبت", on_click=begin, height=52)]
        return out + [box(clock, ft.Text(mime["word"] or "", size=32)),
                      ft.Row([ft.FilledButton("حدس زدند ✓", on_click=result(1)), ft.OutlinedButton("رد کن", on_click=result(0))], wrap=True)]

    app.start([(ft.Icons.QUIZ, "مسابقه", quiz_view), (ft.Icons.THEATER_COMEDY, "پانتومیم", mime_view)])


ft.run(main, assets_dir="assets")
