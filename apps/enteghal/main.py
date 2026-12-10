import io
import os
import shutil
from pathlib import Path

import flet as ft
import segno

import core
from appbase import box, heading, muted, setup


def main(page: ft.Page):
    setup(page, "انتقال فایل")
    mobile = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    folder = (Path(os.getenv("FLET_APP_STORAGE_DATA") or ".") / "shared") if mobile else Path.home() / "Downloads" / "Enteghal"
    folder.mkdir(parents=True, exist_ok=True)
    picker = ft.FilePicker()
    state = {"server": None}
    body = ft.ListView(expand=True, spacing=10)

    def toast(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    def toggle(_):
        if state["server"]:
            state["server"].stop()
            state["server"] = None
        else:
            try:
                state["server"] = core.Server(folder)
            except OSError as e:
                toast(f"شروع نشد: {e}")
        render()

    async def add(_):
        for f in await picker.pick_files(allow_multiple=True, with_data=mobile) or []:
            target = core.free_path(folder, core.safe_name(f.name))
            if f.path:
                shutil.copyfile(f.path, target)
            elif f.bytes is not None:
                target.write_bytes(f.bytes)
        render()

    def card(path):
        async def save(_):
            content = path.read_bytes()
            target = await picker.save_file(file_name=path.name, src_bytes=content)
            if target and not mobile and not page.web:
                Path(target).write_bytes(content)

        def delete(_):
            path.unlink(missing_ok=True)
            render()

        buttons = [ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=delete)]
        if mobile:
            buttons.insert(0, ft.IconButton(ft.Icons.DOWNLOAD, on_click=save))
        return box(ft.Row([ft.Column([ft.Text(path.name), muted(f"{path.stat().st_size / 1048576:.2f} MB")], expand=True, spacing=0), *buttons]))

    def render(_=None):
        server = state["server"]
        top = [muted("هر دو دستگاه روی یک Wi-Fi باشند. ارتباط رمزنگاری نمی‌شود؛ فقط در شبکه‌ی مطمئن استفاده کنید."),
               ft.FilledButton("توقف" if server else "شروع انتقال", on_click=toggle)]
        if server:
            image = io.BytesIO()
            segno.make_qr(server.url).save(image, kind="png", scale=6)
            top += [ft.Image(src=image.getvalue(), width=220, height=220),
                    ft.Text(server.url, selectable=True, rtl=False),
                    muted("QR را با دستگاه دیگر اسکن کنید یا آدرس را در مرورگر آن بنویسید.")]
        body.controls = [heading("انتقال فایل"), box(*top),
                         ft.Row([ft.FilledButton("افزودن فایل برای ارسال", on_click=add),
                                 ft.OutlinedButton("تازه‌سازی", on_click=render)], wrap=True),
                         muted(f"پوشه: {folder}") if not mobile else muted("فایل‌های دریافتی را با دکمه‌ی دانلود ذخیره کنید."),
                         *[card(p) for p in core.listing(folder)]]
        page.update()

    page.add(ft.SafeArea(content=body, expand=True))
    render()


ft.run(main, assets_dir="assets")
