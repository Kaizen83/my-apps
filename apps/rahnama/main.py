import uuid

import flet as ft

import core
import files
from appbase import AMBER, App, box, heading, muted

WIDTH = 340


def main(page: ft.Page):
    app = App(page, "rahnama", "راهنماساز")
    state = {"guide": None, "step": None, "tool": "num", "start": None}

    def load(name):
        return (files.directory(app) / name).read_bytes()

    def go(guide=None, step=None):
        def click(_=None):
            state.update(guide=guide, step=step, start=None)
            app.render()

        return click

    def new_guide(_):
        title = ft.TextField(label="عنوان آموزش")

        def ok():
            if not title.value.strip():
                raise ValueError("عنوان را بنویسید")
            guide = {"id": core.new_id(), "title": title.value.strip(), "steps": []}
            app.data["guides"].insert(0, guide)
            state["guide"] = guide["id"]

        app.form("راهنمای جدید", [title], ok)

    def drop(step):
        (files.directory(app) / step["file"]).unlink(missing_ok=True)

    def step_view(guide, step):
        try:
            picture, (w, h) = core.render(load(step["file"]), step["marks"])
        except OSError:
            return [ft.TextButton("بازگشت", on_click=go(guide["id"])), ft.Text("تصویر این مرحله روی این دستگاه نیست.")]
        height = WIDTH * h / w

        def tap(e):
            point = (min(max(e.local_position.x / WIDTH, 0), 1), min(max(e.local_position.y / height, 0), 1))
            if state["tool"] == "num":
                step["marks"].append({"type": "num", "x": point[0], "y": point[1]})
            elif state["start"] is None:
                state["start"] = point
                app.toast("حالا نوک فلش را لمس کنید")
                return
            else:
                sx, sy = state["start"]
                step["marks"].append({"type": "arrow", "x": sx, "y": sy, "x2": point[0], "y2": point[1]})
                state["start"] = None
            app.commit()

        def tool(e):
            state.update(tool=e.control.value, start=None)

        def undo(_):
            if step["marks"]:
                step["marks"].pop()
                app.commit()

        def caption(e):
            step["caption"] = e.control.value
            app.save()

        def delete(_):
            def apply():
                drop(step)
                guide["steps"].remove(step)
                state["step"] = None
                app.commit()

            app.confirm("مرحله حذف شود؟", apply)

        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go(guide["id"])),
                ft.Dropdown(value=state["tool"], on_select=tool, options=[
                    ft.DropdownOption(key="num", text="شماره: یک لمس"), ft.DropdownOption(key="arrow", text="فلش: ابتدا و نوک")]),
                ft.Row([ft.GestureDetector(ft.Image(src=picture, width=WIDTH, height=height, fit=ft.BoxFit.FILL,
                                                    gapless_playback=True), on_tap_up=tap)], alignment=ft.MainAxisAlignment.CENTER),
                ft.TextField(label="توضیح مرحله", value=step.get("caption", ""), multiline=True, max_lines=5, on_change=caption),
                ft.Row([ft.OutlinedButton("حذف آخرین علامت", on_click=undo), ft.TextButton("حذف مرحله", on_click=delete)], wrap=True)]

    def guide_view(guide):
        async def add(_):
            try:
                picked = await app.pick(["png", "jpg", "jpeg", "webp"])
                if not picked:
                    return
                content = core.prepare_image(picked[1])
            except Exception:
                app.toast("تصویر خوانده نشد")
                return
            name = f"{uuid.uuid4().hex}.png"
            (files.directory(app) / name).write_bytes(content)
            step = {"file": name, "caption": "", "marks": []}
            guide["steps"].append(step)
            state["step"] = len(guide["steps"]) - 1
            app.commit()

        async def export(_):
            try:
                await app.export("guide.html", core.html(guide, load))
            except OSError:
                app.toast("بعضی تصویرها روی این دستگاه نیست")

        def delete(_):
            def apply():
                for step in guide["steps"]:
                    drop(step)
                app.data["guides"].remove(guide)
                state["guide"] = None
                app.commit()

            app.confirm("راهنما حذف شود؟", apply)

        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go()), heading(guide["title"], "+ اسکرین‌شات", add),
                *[box(ft.Text(f"مرحله {i + 1}", color=AMBER), muted(s.get("caption") or "بدون توضیح"), on_click=go(guide["id"], i))
                  for i, s in enumerate(guide["steps"])],
                ft.Row([ft.FilledButton("خروجی راهنما", on_click=export, disabled=not guide["steps"]),
                        ft.TextButton("حذف", on_click=delete)], wrap=True)]

    def view():
        guide = next((g for g in app.data["guides"] if g["id"] == state["guide"]), None)
        if guide and state["step"] is not None and state["step"] < len(guide["steps"]):
            return step_view(guide, guide["steps"][state["step"]])
        if guide:
            return guide_view(guide)
        return [heading("راهنماها", "+ راهنما", new_guide),
                muted("خروجی یک فایل HTML است که در مرورگر باز و چاپ یا PDF می‌شود."),
                *[box(ft.Text(g["title"]), muted(f"{len(g['steps'])} مرحله"), on_click=go(g["id"])) for g in app.data["guides"]]]

    app.start([(ft.Icons.INTEGRATION_INSTRUCTIONS, "راهنماها", view)])


ft.run(main, assets_dir="assets")
