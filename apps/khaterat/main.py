import asyncio
import uuid
from datetime import date
from pathlib import Path

import flet as ft

import core
import files
from appbase import App, box, heading, muted
from ui import area, field

IMAGES = ("jpg", "jpeg", "png", "webp")
KINDS = (*IMAGES, "mp3", "m4a", "wav", "ogg", "aac", "mp4", "mov", "3gp", "webm", "pdf")


def main(page: ft.Page):
    app = App(page, "khaterat", "خاطرات")
    state = {"cipher": None, "open": None}

    def lock(_=None):
        state.update(cipher=None, open=None)
        app.render()

    def gate():
        first = not app.data["salt"]
        password = field("رمز", password=True, can_reveal_password=True)
        repeat = field("تکرار رمز", password=True)

        async def enter(_):
            try:
                if first:
                    if password.value != repeat.value:
                        raise ValueError("دو رمز یکسان نیستند")
                    state["cipher"] = await asyncio.to_thread(core.create, app.data, password.value)
                    app.save()
                else:
                    state["cipher"] = await asyncio.to_thread(core.unlock, app.data, password.value)
            except ValueError as e:
                app.toast(str(e))
                return
            app.render()

        password.on_submit = enter
        note = "یک رمز بسازید. اگر فراموش شود، خاطرات قابل بازیابی نیستند." if first else "برای دیدن خاطرات رمز را وارد کنید."
        return [heading("خاطرات"), box(muted(note), password, *([repeat] if first else []),
                                         ft.FilledButton("ساخت" if first else "ورود", on_click=enter))]

    def write(entry, value):
        entry["blob"] = core.seal(state["cipher"], value)
        app.commit()

    def edit(entry=None):
        value = core.open_entry(state["cipher"], entry) if entry else {"title": "", "text": "", "kinds": {}}
        title, text = field("عنوان", value["title"]), area("امروز چه گذشت؟", value["text"], 6)

        def ok():
            if not title.value.strip() and not text.value.strip():
                raise ValueError("چیزی بنویسید")
            value.update(title=title.value.strip() or "بدون عنوان", text=text.value.strip())
            blob = core.seal(state["cipher"], value)
            if entry:
                entry["blob"] = blob
            else:
                new = {"id": core.new_id(), "date": date.today().isoformat(), "files": [], "blob": blob}
                app.data["entries"].insert(0, new)
                state["open"] = new["id"]

        app.form("خاطره", [title, text], ok)

    def go(entry_id):
        def click(_):
            state["open"] = entry_id
            app.render()

        return click

    def attachment(entry, value, name):
        path = files.directory(app) / name
        ext = value["kinds"].get(name, "bin")
        if not path.exists():
            return muted("فایل روی این دستگاه نیست")
        try:
            content = state["cipher"].decrypt(path.read_bytes())
        except Exception:
            return muted("فایل خوانده نشد")

        async def save(_):
            await app.export(f"memory.{ext}", content)

        def delete(_):
            def apply():
                entry["files"].remove(name)
                value["kinds"].pop(name, None)
                path.unlink(missing_ok=True)
                write(entry, value)

            app.confirm("فایل حذف شود؟", apply)

        preview = ft.Image(src=content, height=200) if ext in IMAGES else ft.Text(f"فایل {ext}")
        return box(preview, ft.Row([ft.TextButton("ذخیره‌ی بدون رمز", on_click=save), ft.TextButton("حذف", on_click=delete)]))

    def detail(entry):
        value = core.open_entry(state["cipher"], entry)

        async def attach(_):
            picked = await app.pick(list(KINDS))
            if not picked:
                return
            ext = Path(picked[0]).suffix.lower().lstrip(".")
            if ext not in KINDS or len(picked[1]) > 10 * 1024 * 1024:
                app.toast("عکس، صدا یا ویدیو تا ۱۰ مگابایت")
                return
            name = f"{uuid.uuid4().hex}.enc"
            (files.directory(app) / name).write_bytes(state["cipher"].encrypt(picked[1]))
            entry["files"].append(name)
            value["kinds"][name] = ext
            write(entry, value)

        def remove(_):
            def apply():
                files.remove(app, entry)
                app.data["entries"].remove(entry)
                state["open"] = None
                app.commit()

            app.confirm("خاطره حذف شود؟", apply)

        return [ft.TextButton("بازگشت", icon=ft.Icons.ARROW_BACK, on_click=go(None)), heading(value["title"]),
                muted(core.shamsi(entry["date"])), box(ft.Text(value["text"], selectable=True)),
                *[attachment(entry, value, n) for n in entry["files"]],
                ft.Row([ft.FilledButton("+ عکس، صدا یا ویدیو", on_click=attach), ft.OutlinedButton("ویرایش", on_click=lambda _: edit(entry)),
                        ft.TextButton("حذف", on_click=remove)], wrap=True)]

    def view():
        # data may have been replaced by restore or sync
        if state["cipher"] and not core.valid(app.data, state["cipher"]):
            state.update(cipher=None, open=None)
        if not state["cipher"]:
            return gate()
        entry = next((x for x in app.data["entries"] if x["id"] == state["open"]), None)
        if entry:
            return detail(entry)
        return [heading("خاطرات", "+ جدید", lambda _: edit()), ft.TextButton("قفل کردن", icon=ft.Icons.LOCK, on_click=lock),
                *[box(ft.Text(core.open_entry(state["cipher"], x)["title"]), muted(core.shamsi(x["date"])), on_click=go(x["id"]))
                  for x in app.data["entries"][:100]]]

    def lifecycle(e):
        if e.state == ft.AppLifecycleState.HIDE and state["cipher"] and not state["picking"]:
            lock()

    state["picking"] = False
    original = app.pick

    async def pick(extensions):
        # opening the file chooser also hides the app; do not lock for that
        state["picking"] = True
        try:
            return await original(extensions)
        finally:
            state["picking"] = False

    app.pick = pick
    page.on_app_lifecycle_state_change = lifecycle
    app.start([(ft.Icons.LOCK, "خاطرات", view)])


ft.run(main, assets_dir="assets")
