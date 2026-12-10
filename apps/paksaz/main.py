import asyncio
from datetime import date
from pathlib import Path

import flet as ft

import core
from appbase import MUTED, box, heading, muted, setup


def main(page: ft.Page):
    setup(page, "پاک‌ساز")
    picker = ft.FilePicker()
    state = {"files": [], "groups": [], "selected": set(), "busy": False}
    folder = ft.TextField(label="مسیر پوشه", expand=True, value=str(Path.home() / "Downloads"))
    status = ft.Text("", color=MUTED)
    results = ft.ListView(expand=True, spacing=8)

    def toast(text):
        page.show_dialog(ft.SnackBar(ft.Text(text)))

    def check(path, label):
        def change(e):
            (state["selected"].add if e.control.value else state["selected"].discard)(path)

        return ft.Checkbox(label=label, value=path in state["selected"], on_change=change)

    def show():
        results.controls = []
        if state["groups"]:
            results.controls.append(heading("تکراری‌ها"))
            for size, paths in state["groups"][:100]:
                results.controls.append(box(muted(f"{len(paths)} نسخه، هر کدام {core.human(size)}"),
                                            *[check(p, p) for p in paths]))
        if state["files"]:
            results.controls.append(heading("بزرگ‌ترین فایل‌ها"))
            results.controls += [check(p, f"{core.human(s)}  —  {p}") for p, s in state["files"][:40]]
        page.update()

    async def scan(_):
        if state["busy"]:
            return
        state["busy"] = True
        status.value = "در حال اسکن…"
        page.update()
        try:
            root = folder.value.strip()
            if not root or not Path(root).is_dir():
                raise ValueError("پوشه پیدا نشد")
            files = await asyncio.to_thread(core.scan, root)
            groups = await asyncio.to_thread(core.duplicates, files)
            state.update(files=files, groups=groups, selected=set())
            waste = sum(s * (len(p) - 1) for s, p in groups)
            status.value = (f"{len(files)} فایل، {core.human(sum(s for _, s in files))}  |  "
                            f"{len(groups)} گروه تکراری، فضای قابل آزادسازی {core.human(waste)}")
        except (ValueError, OSError) as e:
            status.value = str(e)
        state["busy"] = False
        show()

    async def browse(_):
        path = await picker.get_directory_path()
        if path:
            folder.value = path
            page.update()

    def select_copies(_):
        # keeps the first (shortest path) copy of every group
        state["selected"] = {p for _, paths in state["groups"][:100] for p in paths[1:]}
        show()

    def ask_delete(_):
        if not state["selected"] or state["busy"]:
            toast("فایلی انتخاب نشده")
            return

        async def yes(_):
            page.pop_dialog()
            state["busy"] = True
            status.value = "در حال انتقال…"
            page.update()
            deleted, skipped = await asyncio.to_thread(core.trash, state["selected"], state["groups"])
            gone = set(deleted)
            state["files"] = [f for f in state["files"] if f[0] not in gone]
            state["groups"] = [(s, left) for s, paths in state["groups"]
                               if len(left := [p for p in paths if p not in gone]) > 1]
            state.update(selected=set(), busy=False)
            status.value = f"{len(deleted)} فایل به Recycle Bin رفت" + (f"؛ {len(skipped)} فایل رد شد" if skipped else "")
            show()

        names = "\n".join(sorted(state["selected"])[:10])
        page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"{len(state['selected'])} فایل به Recycle Bin برود؟"),
            content=ft.Column([ft.Text(names, size=12, rtl=False),
                               ft.Text("در فلش و هارد اکسترنال ممکن است حذف دائمی باشد.", color="#f5b942")],
                              tight=True, scroll=ft.ScrollMode.AUTO),
            actions=[ft.TextButton("بله", on_click=yes), ft.TextButton("خیر", on_click=lambda _: page.pop_dialog())]))

    async def save_report(_):
        content = core.report(state["files"], state["groups"])
        path = await picker.save_file(file_name=f"paksaz-{date.today()}.csv", src_bytes=content)
        if path and not page.web:
            Path(path).write_bytes(content)
            toast("گزارش ذخیره شد")

    page.add(heading("پاک‌ساز"),
             ft.Row([folder, ft.IconButton(ft.Icons.FOLDER_OPEN, on_click=browse)]),
             ft.Row([ft.FilledButton("اسکن", on_click=scan), ft.OutlinedButton("انتخاب نسخه‌های اضافه", on_click=select_copies),
                     ft.OutlinedButton("انتقال به Recycle Bin", on_click=ask_delete),
                     ft.TextButton("ذخیره‌ی گزارش", on_click=save_report)], wrap=True),
             status, results)


ft.run(main, assets_dir="assets")
