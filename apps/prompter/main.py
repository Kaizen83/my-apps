import asyncio

import flet as ft

import core
from appbase import App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "prompter", "تله‌پرامپتر")
    settings = {"speed": 40, "size": 34, "mirror": False}
    state = {"playing": False}

    def edit(script=None):
        title = ft.TextField(label="عنوان", value=(script or {}).get("title", ""))
        text = ft.TextField(label="متن", value=(script or {}).get("text", ""), multiline=True, min_lines=8, max_lines=14)

        def ok():
            if not title.value.strip() or not text.value.strip():
                raise ValueError("عنوان و متن لازم است")
            values = {"title": title.value.strip(), "text": text.value.strip()}
            if script:
                script.update(values)
            else:
                app.data["scripts"].insert(0, {"id": core.new_id(), **values})

        app.form("ویرایش" if script else "متن جدید", [title, text], ok)

    def play(script):
        persian = any("\u0600" <= c <= "\u06ff" for c in script["text"])
        area = ft.Column(scroll=ft.ScrollMode.HIDDEN, expand=True, controls=[
            ft.Container(height=250),
            ft.Text(script["text"], size=settings["size"], text_align=ft.TextAlign.CENTER, rtl=persian),
            ft.Container(height=500)], horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        button = ft.IconButton(ft.Icons.PLAY_ARROW, icon_size=40)

        async def scroll():
            while state["playing"]:
                await area.scroll_to(delta=settings["speed"] / 10, duration=100, curve=ft.AnimationCurve.LINEAR)
                await asyncio.sleep(0.1)

        def toggle(_):
            state["playing"] = not state["playing"]
            button.icon = ft.Icons.PAUSE if state["playing"] else ft.Icons.PLAY_ARROW
            page.update()
            if state["playing"]:
                page.run_task(scroll)

        async def restart(_):
            await area.scroll_to(offset=0)

        def back(_):
            state["playing"] = False
            page.views.pop()
            page.update()

        def speed(e):
            settings["speed"] = e.control.value

        button.on_click = toggle
        mirrored = ft.Container(area, expand=True, scale=ft.Scale(scale_x=-1 if settings["mirror"] else 1, scale_y=1))
        page.views.append(ft.View(route="/play", bgcolor="#000000", controls=[ft.SafeArea(expand=True, content=ft.Column([
            mirrored,
            ft.Row([ft.IconButton(ft.Icons.CLOSE, on_click=back), ft.IconButton(ft.Icons.REPLAY, on_click=restart), button,
                    ft.Slider(min=10, max=150, value=settings["speed"], on_change=speed, expand=True)])]))]))
        page.update()

    def view():
        def size(e):
            settings["size"] = e.control.value

        def mirror(e):
            settings["mirror"] = e.control.value

        out = [heading("تله‌پرامپتر", "+ متن", lambda _: edit()),
               box(muted("اندازه‌ی خط"), ft.Slider(min=20, max=70, value=settings["size"], on_change=size),
                   ft.Switch(label="حالت آینه‌ای", value=settings["mirror"], on_change=mirror))]
        for script in app.data["scripts"]:
            def delete(_, script=script):
                def apply():
                    app.data["scripts"].remove(script)
                    app.commit()

                app.confirm("حذف شود؟", apply)

            out.append(box(ft.Text(script["title"]), ft.Row([
                ft.FilledButton("اجرا", on_click=lambda _, s=script: play(s)),
                ft.OutlinedButton("ویرایش", on_click=lambda _, s=script: edit(s)),
                ft.TextButton("حذف", on_click=delete)], wrap=True)))
        return out

    app.start([(ft.Icons.SLIDESHOW, "متن‌ها", view)])


ft.run(main, assets_dir="assets")
