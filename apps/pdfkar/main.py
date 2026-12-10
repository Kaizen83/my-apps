from pathlib import Path

import flet as ft

import core
from appbase import box, heading, muted, setup


def main(page: ft.Page):
    setup(page, "کارگاه PDF")
    picker = ft.FilePicker()

    def toast(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    async def pick(extensions, many=False):
        found = await picker.pick_files(allowed_extensions=extensions, file_type=ft.FilePickerFileType.CUSTOM,
                                        allow_multiple=many, with_data=True) or []
        return [(f.name, f.bytes or Path(f.path).read_bytes()) for f in found]

    async def save(name, content):
        path = await picker.save_file(file_name=name, src_bytes=content)
        mobile = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
        if path and not mobile and not page.web:
            Path(path).write_bytes(content)
        if path:
            toast("ذخیره شد")

    def job(name, extensions_many, make):
        async def click(_):
            try:
                files = await pick(["pdf"], extensions_many)
                if files:
                    await save(name, await make(files))
            except ValueError as e:
                toast(str(e))
            except Exception as e:
                toast(f"انجام نشد: {e}")

        return click

    pages = ft.TextField(label="صفحه‌ها مثل 1-3,5 (خالی = همه)")
    rotate = ft.Dropdown(label="چرخش", value="0", options=[ft.DropdownOption(key=k, text=t) for k, t in
                         (("0", "بدون چرخش"), ("90", "۹۰ درجه"), ("180", "۱۸۰ درجه"), ("270", "۲۷۰ درجه"))])
    mark = ft.TextField(label="متن واترمارک (انگلیسی)", value="CONFIDENTIAL", rtl=False)
    corner = ft.Dropdown(label="جای مهر", value="br", options=[ft.DropdownOption(key=k, text=t) for k, t in
                         (("br", "پایین راست"), ("bl", "پایین چپ"), ("tr", "بالا راست"), ("tl", "بالا چپ"))])
    width = ft.Slider(min=10, max=60, divisions=10, value=25, label="{value}%")
    stamp_pages = ft.TextField(label="روی کدام صفحه‌ها (خالی = همه)")

    async def do_merge(files):
        return core.merge([raw for _, raw in files])

    async def do_extract(files):
        return core.extract(files[0][1], pages.value, int(rotate.value))

    async def do_mark(files):
        return core.watermark(files[0][1], mark.value)

    async def do_stamp(files):
        picture = await pick(["png", "jpg", "jpeg"])
        if not picture:
            raise ValueError("تصویر انتخاب نشد")
        return core.stamp(files[0][1], picture[0][1], stamp_pages.value, corner.value, width.value)

    page.add(ft.SafeArea(expand=True, content=ft.ListView(expand=True, spacing=10, controls=[
        heading("کارگاه PDF"), muted("فایل اصلی تغییر نمی‌کند؛ خروجی جدا ذخیره می‌شود. همه‌چیز روی دستگاه خودتان انجام می‌شود."),
        box(ft.Text("ادغام"), muted("فایل‌ها به ترتیبی که برمی‌گردند کنار هم قرار می‌گیرند."),
            ft.FilledButton("انتخاب چند PDF", on_click=job("merged.pdf", True, do_merge))),
        box(ft.Text("جدا کردن و چرخاندن"), pages, rotate, ft.FilledButton("انتخاب PDF", on_click=job("pages.pdf", False, do_extract))),
        box(ft.Text("واترمارک"), mark, ft.FilledButton("انتخاب PDF", on_click=job("watermarked.pdf", False, do_mark))),
        box(ft.Text("امضا یا مهر تصویری"), muted("اول PDF و بعد تصویر امضا (ترجیحاً PNG بدون پس‌زمینه). این امضای دیجیتال رسمی نیست."),
            corner, width, stamp_pages, ft.FilledButton("انتخاب فایل‌ها", on_click=job("signed.pdf", False, do_stamp))),
    ])))


ft.run(main, assets_dir="assets")
