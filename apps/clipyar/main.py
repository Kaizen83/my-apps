import asyncio

import flet as ft

import core
from appbase import App, box, heading, muted


def main(page: ft.Page):
    app = App(page, "clipyar", "کلیپ‌یار")
    state = {"q": "", "paused": False, "last": None}
    results = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    clipboard = ft.Clipboard()

    def card(clip):
        async def copy(_):
            state["last"] = clip["text"]
            await clipboard.set(clip["text"])
            app.toast("کپی شد")

        def pin(_):
            clip["pinned"] = not clip["pinned"]
            app.save()
            fill()
            page.update()

        def delete(_):
            app.data["clips"].remove(clip)
            app.save()
            fill()
            page.update()

        return box(ft.Text(clip["text"][:300], max_lines=4), ft.Row([
            muted(clip["time"].replace("T", " ")),
            ft.Row([ft.IconButton(ft.Icons.PUSH_PIN if clip["pinned"] else ft.Icons.PUSH_PIN_OUTLINED, on_click=pin),
                    ft.IconButton(ft.Icons.COPY, on_click=copy), ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=delete)], tight=True)],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN))

    def fill():
        q = state["q"].lower()
        rows = [c for c in app.data["clips"] if q in c["text"].lower()]
        results.controls = [card(c) for c in sorted(rows, key=lambda c: not c["pinned"])[:60]]

    def view():
        def search(e):
            state["q"] = e.control.value
            fill()
            page.update()

        def pause(e):
            state["paused"] = e.control.value

        def clear(_):
            def apply():
                app.data["clips"] = [c for c in app.data["clips"] if c["pinned"]]
                app.commit()

            app.confirm("تاریخچه پاک شود؟ سنجاق‌شده‌ها می‌مانند.", apply)

        fill()
        return [heading("کلیپ‌یار"),
                muted("تا برنامه باز است (می‌تواند Minimize باشد) متن‌های کپی‌شده ثبت می‌شوند. پیش از کپی رمز عبور، ثبت را متوقف کنید."),
                ft.Row([ft.Switch(label="توقف ثبت", value=state["paused"], on_change=pause), ft.TextButton("پاک کردن", on_click=clear)], wrap=True),
                ft.TextField(label="جستجو", value=state["q"], on_change=search), results]

    async def watch():
        # what is already on the clipboard at start is not recorded
        try:
            state["last"] = await clipboard.get()
        except Exception:
            pass
        while True:
            await asyncio.sleep(1)
            try:
                text = await clipboard.get()
            except Exception:
                continue
            if text == state["last"]:
                continue
            state["last"] = text
            if not state["paused"] and core.add(app.data, text):
                app.save()
                if page.navigation_bar.selected_index == 0:
                    fill()
                    page.update()

    app.start([(ft.Icons.CONTENT_PASTE, "تاریخچه", view)])
    page.run_task(watch)


ft.run(main, assets_dir="assets")
